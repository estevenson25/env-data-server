"""
locate.py

This is a script used for testing wifi geolocation.
It scans local environment for nearby wifi networks and send the mac addresses and
signal strengths to Google Geolocation API, then prints the latitude and longitude coordinates.
"""

# Standard library imports
import subprocess, json, re
import os

# Third-party imports
from dotenv import load_dotenv
import requests

load_dotenv()
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")

# Scan for nearby wifi networks
result = subprocess.run(["sudo", "/usr/sbin/iwlist", "wlan0", "scan"], capture_output=True, text=True)

if result.returncode != 0:
	print("Error:", result.stderr)

lines = result.stdout.split('\n')
wifi_list = []

current_address = None

# Parse the output to extract mac addresses and signal strengths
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
		if len(wifi_list) >= 3:
			break

# Keep top 3 networks as Google's Geolocation API needs 3
wifi_list = wifi_list[:3]

# Format the payload for Google API
payload = {
	"considerIP": "false",
	"wifiAccessPoints": wifi_list
}

# Send the request and print coordinates
url = f"https://www.googleapis.com/geolocation/v1/geolocate?key={GOOGLE_API_KEY}"

print("\nSending data to Google...")
response = requests.post(url, json=payload)

if response.status_code == 200:
	data = response.json()
	print("Latitude:", data["location"]["lat"])
	print("Longitude:", data["location"]["lng"])
	print("Accuracy (meters):", data["accuracy"])
else:
	print("Error:", response.status_code)
	print(response.text)
