"""
sender.py

This script runs on Raspberry Pi during normal operation.
It communicates with the PMS5003 particulate sensor over serial.
It determined the device's location using wifi geolocation, and securely transmits the data
to the Flask backend using an API key.
"""

# Standard library imports
import serial, time, subprocess, json, re
import os

# Third-party imports
import requests
from dotenv import load_dotenv

load_dotenv()
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")

# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------
def get_location():
	"""Determines the device's location using nearby wifi networks."""

	# Scans for nearby wifi networks
	result = subprocess.run(["sudo", "/usr/sbin/iwlist", "wlan0", "scan"], capture_output=True, text=True)

	if result.returncode != 0:
        	print("Error:", result.stderr)

	lines = result.stdout.split('\n')
	wifi_list = []

	current_address = None

	# Extracts mac addresses and signal strengths
	for line in lines:
        	if "Address:" in line:
                	current_address = line.split()[-1]
        	elif "Signal level=" in line:
                	match = re.search(r"-?\d+", line)
                	if match and current_address:
                        	signal = int(match.group())

                	wifi_list.append({
                        	"macAddress": current_address,
                        	"signalStrength": signal
                	})
                	current_address = None
                	if len(wifi_list) >= 3: # Googles geolocation API requires atleast 3 networks for accuracy
                        	break

	wifi_list = wifi_list[:3]
	payload = {
        	"considerIP": "false",
        	"wifiAccessPoints": wifi_list
	}

	# Send list of wifi networks to Google's Geolocation API
	url = f"https://www.googleapis.com/geolocation/v1/geolocate?key={GOOGLE_API_KEY}"

	print("\nSending data to Google...")
	response = requests.post(url, json=payload)

	if response.status_code == 200:
		data = response.json()
		lat = data["location"]["lat"]
		lng = data["location"]["lng"]
		return lat, lng
	else:
		print("Google API Error:", response.text)
		return None, None

# ---------------------------------------------------------
# MAIN SENDER LOGIC
# ---------------------------------------------------------

# Hardware and network configuration
PORT = '/dev/serial0'
BAUD = 9600
WINDOWS_IP = 'YOUR_SERVER_IP_HERE' # Replace with the IP of your Flask server
URL = f'http://{WINDOWS_IP}:5000/api/upload'

# Load the API key given by captive portal
try:
	api_key_path = os.path.expanduser("~/api_key.txt")
	with open(api_key_path, "r") as f:
		API_KEY = f.read().strip()
except FileNotFoundError:
	print("Error: api_key.txt not found. Please run the captive portal setup.")
	exit(1)

print("Connecting to sensor...")
ser = serial.Serial(PORT, BAUD, timeout=2.0)

print("Connected! Sending data to the server")

# Find device's location once on startup
try:
	print("Finding location...")
	lat, lng = get_location()
	print(f"Location found: {lat}, {lng}")

	# Loop to read and send sensor data
	while True:
		ser.reset_input_buffer()

		# Check for start bytes of valid sensor packet (0x42, 0x4D)
		if ser.read(1) == b'\x42' and ser.read(1) == b'\x4d':
			data = ser.read(30)
			if len(data) == 30:
				# Validate checksum to ensure data integrity
				checksum = (data[28] << 8) | data[29]
				if (0x42 + 0x4D + sum(data[:28])) == checksum:

					# Extract PM values by shifting bytes
					pm1 = (data[8] << 8) | data[9]
					pm25 = (data[10] << 8) | data[11]
					pm10 = (data[12] << 8) | data[13]

					# Create payload with data and location
					payload = {"pm1": pm1, "pm25": pm25, "pm10": pm10, "latitude": lat, "longitude": lng}
					headers = {"Authorization": API_KEY}

					# Send data to backend
					try:
						response = requests.post(URL, json=payload, headers=headers, timeout=5)
						print(f"Sent PM1: {pm1}, PM2.5: {pm25}, PM10: {pm10} -> {response.status_code}")
						print(response.text)
					except requests.RequestException as e:
						print(f"Failed to reach server: {e}")

					# Wait 5 seconds before next reading
					time.sleep(5)
except KeyboardInterrupt:
	print("\nStopping...")
finally:
	ser.close()
	print("Serial port closed.")
