"""
portal.py

This script runs on the Raspberry Pi during initial setup. It hosts a local web server
(captive portal) that allows users to connect to the Pi's hotspot, enter home wifi information
and provision the device by fetching an API key from the backend.
"""

# Standard library imports
import subprocess
import time
import threading
import os

# Third-party imports
from flask import Flask, render_template, request, redirect
import requests

app = Flask(__name__)

# ---------------------------------------------------------
# WEB ROUTES
# ---------------------------------------------------------

@app.route("/")
def home():
	"""Serves the main setup page."""
	return render_template("portal.html")

@app.route("/connect", methods=["POST"])
def connect():
	"""Receives wifi credentials and begins background connection process"""
	ssid = request.form.get("ssid")
	password = request.form.get("password")
	username = request.form.get("username")
	def do_connection():
		"""Handles wifi handover and provisioning the background"""
		time.sleep(2)

		# Find active hotspot connection and bring it down
		hotspot_name = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"], capture_output=True, text=True)
		for line in hotspot_name.stdout.splitlines():
			if "wireless" in line:
				name = line.split(":")[0]
				subprocess.run(["sudo", "nmcli", "connection", "down", name])
				break

		time.sleep(5)

		# Create and activate new home wifi connection
		subprocess.run(["sudo", "nmcli", "connection", "add", "type", "wifi", "con-name", "home-wifi", "ifname", "wlan0", "ssid", ssid, "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password])

		subprocess.run(["sudo", "nmcli", "connection", "up", "home-wifi"])

		# Wait for network to stabilize and then request API key
		time.sleep(15)
		try:
			flask_url = "http://YOUR_SERVER_IP_HERE:5000/api/provision"
			print(f"Attempting to provision via {flask_url}...")
			response = requests.post(flask_url, json={"username": username})
			print("Response status:", response.status_code)
			print("Response text:", response.text)

			if response.status_code == 200:
				api_key = response.json().get("api-key")

				# Save key locally so sender.py can use it
				api_key_path = os.path.expanduser("~/api_key.txt")
				with open(api_key_path, "w") as f:
					f.write(api_key)
				print("Successfully provisioned API key.")

				# Kill the portal script so system can restart boot.py
				os._exit(0)
			else:
				print("Provisioning failed:", response.text)
		except Exception as e:
			print("Error connecting to server", e)

	# Start connection process in a background thread so browser can load success message
	threading.Thread(target=do_connection).start()

	return "<h1>Connected! You may now close this page.</h1>"

# ---------------------------------------------------------
# CAPTIVE PORTAL DETECTION ROUTES
# --------------------------------------------------------
@app.route("/generate_204")
@app.route("/hotspot-detect.html")
@app.route("/connecttest.txt")
def captive_portal_detect():
	"""Intercepts OS connectivity and redirects to setup page"""
	return redirect("http://10.42.0.1/")

if __name__ == "__main__":
	# Run on port 80 to act as a local web server
	app.run(host="0.0.0.0", port=80, debug=False)
