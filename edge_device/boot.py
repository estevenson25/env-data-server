"""
boot.py

This script runs on startup via systemd.
It acts as a router, checking if the device has wifi credentials and an API key.
If it does, it will start the data sender (PMS5003). If it does not it launches the captive portal for setup.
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

HOME_DIR = os.path.expanduser("~")
API_KEY_PATH = os.path.join(HOME_DIR, "api_key.txt")
SENDER_PATH = os.path.join(HOME_DIR, "sender.py")
PORTAL_PATH = os.path.join(HOME_DIR, "portal.py")

# Check if an API key file exists
has_api_key = os.path.exists(API_KEY_PATH)

if active_wifi and has_api_key:
	print("Wi-Fi and API_Key found! Starting normal data sender...")
	subprocess.run(["python3", SENDER_PATH])
else:
	print("No Wi-Fi or no API key found. Starting Captive Portal...")

	# Broadcast setup hotspot
	subprocess.run(["sudo", "nmcli", "device", "wifi", "hotspot", "ifname", "wlan0", "ssid", "AQI-Kit_Setup", "password", "password"])

	# Start local web server for captive portal
	subprocess.run(["sudo", "python3", PORTAL_PATH])
