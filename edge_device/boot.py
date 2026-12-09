"""
boot.py

This script runs on startup via systemd.
It acts as a route, checking if the device has wifi credentials and an API key.
If it does, it will start the data sender (PMS5003). If it does not it launches the captive portal for setep.
"""

# Standard library imports
import subprocess
import time
import os

print("Boot script started. Checking for Wi-Fi...")

# Wait for the network to initialize
time.sleep(10)

# Check for an active wifi connection
result = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"], capture_output=True, text=True)
active_wifi = "yes" in result.stdout

# Check if an API key file exists
has_api_key = os.path.exists("/home/estevenson6/api_key.txt")

if active_wifi and has_api_key:
	print("Wi-Fi and API_Key found! Starting normal data sender...")
	subprocess.run(["python3", "/home/estevenson6/sender.py"])
else:
	print("No Wi-Fi or no API key found. Starting Captive Portal...")

	# Broadcast setup hotspot
	subprocess.run(["sudo", "nmcli", "device", "wifi", "hotspot", "ifname", "wlan0", "ssid", "AQI-Kit_Setup", "password", "password"])

	# Start local web server for captive portal
	subprocess.run(["sudo", "python3", "/home/estevenson6/portal.py"])
