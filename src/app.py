from flask import Flask, jsonify, render_template, request
import requests
from dotenv import load_dotenv
import os

load_dotenv()

OPENAQ_API_KEY = os.environ.get("OPENAQ_API_KEY")

app = Flask(__name__)


@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

@app.route("/aqi/<country>")
def get_aqi(country):

    url = "https://api.openaq.org/v3/locations"
    headers = {"X-API-Key": OPENAQ_API_KEY}
    params = {
        "iso": country.upper(),
        "limit": 5
        }
    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({
            "error": "Failed to fetch data from OpenAQ",
            "status_code": response.status_code,
            "details": response.text
        }), response.status_code

@app.route("/map")
def map_page():
    """Serve the interactive map page."""
    return render_template("map.html")

@app.route("/aqi/coords")
def get_aqi_by_coords():
    """Receive lat/lng from the map and query EponAQ by proximity"""

    lat = request.args.get("lat")
    lng = request.args.get("lng")
    radius = request.args.get("radius", 25000) # 25000 meters, max 250km?

    if not lat or not lng:
        return jsonify({"error": "Missing lat/lng parameters"}), 400

    url = "https://api.openaq.org/v3/locations"
    headers = {"X-API-Key": OPENAQ_API_KEY}
    params = {
        "coordinates": f"{lat},{lng}",
        "radius": radius,
        "limit": 1
    }

    response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({
            "error": "Failed to fetch data from OpenAQ",
            "status_code": response.status_code,
            "details": response.text
        }), response.status_code

if __name__ == "__main__":
    app.run(debug=True)