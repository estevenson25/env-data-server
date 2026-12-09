"""
routes.py

This module contains all the HTTP routing logic for the application.
It defines the web page routes (dashboard, map, login) and the API 
endpoints used by the Raspberry Pi hardware and front-end JavaScript.
"""

# Standard library imports
import os
import json
import secrets
from datetime import datetime, UTC, timedelta

# Third-party imports
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
import requests

# Local application imports
from .models import db, User, Reading, OpenAQCache
from .aqi_calc import get_aqi_status

# Load environment variables
OPENAQ_API_KEY = os.environ.get("OPENAQ_API_KEY")

# Initialize the Flask Blueprint
main = Blueprint('main', __name__)

# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def generate_api_key():
    """Generates a raw API key and its corresponding hash."""
    # Generate a secure URL-safe string for the raw key
    raw_key = f"kit_{secrets.token_urlsafe(24)}"

    # Hash the key using PBKDF2 so the raw key is never stored in the database
    key_hash = generate_password_hash(raw_key, method='pbkdf2:sha256')

    return raw_key, key_hash

# ---------------------------------------------------------
# WEB PAGE ROUTES
# ---------------------------------------------------------

@main.route("/")
def home():
    """The homepage."""
    return "<h1>Home</h1><a href='/register'>Register</a> | <a href='/login'>Login</a> | <a href='/map'>Map</a>"


@main.route("/register", methods=['GET', 'POST'])
def register():
    """Handles user registration"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "Username taken <a href='/register'Try again</a>"

        # Hash the password before storing to ensure security
        new_user = User(username=username, password_hash=generate_password_hash(password, method='pbkdf2:sha256'))

        db.session.add(new_user)
        db.session.commit()

        return f"User {username} created!<br> <a href='/login'>Login Here</a>"

    # if method is GET, just show form

    return """
        <form method="POST">
            <input type="text" name="username" placeholder="Username" required><br><br>
            <input type="password" name ="password" placeholder="Password" required><br><br>
            <button type="submit">Register</button>
        </form>
    """

@main.route("/login", methods=['GET', 'POST'])
def login():
    """Handles user login."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('main.dashboard'))
        else:
            return "Invalid credentials. <a href='/login'>Try again</a>"

    return """
        <form method='POST'>
            <input type="text" name="username" placeholder="Username" required><br><br>
            <input type="password" name="password" placeholder="Password" required><br><br>
            <button type="submit">Login</button>
        </form>
    """

@main.route("/logout")
@login_required
def logout():
    """Logs the user out and clears their session."""
    logout_user()
    return redirect(url_for('main.home'))

@main.route("/map")
def map_page():
    """Serves map functionality for global OpenAQ data"""
    return render_template("map.html")

@main.route("/trends")
@login_required
def trends_page():
    """Serves the Chart.js trends page for the user's local sensor data."""
    return render_template("trends.html")

@main.route("/dashboard")
@login_required
def dashboard():
    """Serves the user dashboard, showing the kit status and latest readings."""
    is_online = False

    # Fetch the user's most recent reading from their sensor
    latest_reading = Reading.query.filter_by(user_id=current_user.id).order_by(Reading.timestamp.desc()).first()
    
    aqi_info = None
    if latest_reading:
        aqi_info = get_aqi_status(latest_reading.pm25)
    
        # The kit is considered "online" if a reading arrived in the last 60 seconds
        now = datetime.now(UTC)
        ts = latest_reading.timestamp
        if (now - ts).total_seconds() < 60:
            is_online = True

    return render_template('dashboard.html', user=current_user, reading=latest_reading, is_online=is_online, aqi_info=aqi_info)

# ---------------------------------------------------------
# API ROUTES 
# ---------------------------------------------------------

@main.route("/api/provision", methods=["POST"])
def provision():
    """Handles 'zero-touch' provisioning. Validates the user and generates an API key."""
    data = request.json
    username = data.get("username")

    # Search for the user the Pi is trying to link to
    current_user = User.query.filter_by(username=username).first()
    if current_user == None:
        return jsonify({"error": "Unauthorized"}), 404
    
    # Generate a new key and save the hash to user's account
    else:
        new_api_key = generate_api_key()
        current_user.api_key_hash = new_api_key[1]
        db.session.commit()

    # Return raw key to the Pi so it can allocate it and begin sending data
    return jsonify({"api-key": new_api_key[0]}), 200

@main.route("/api/upload", methods=['POST'])
def upload():
    """Receives sensor data from the Raspberry Pi."""
    api_key = request.headers.get('Authorization')
    if not api_key:
        return jsonify({"error": "Unauthorized"}), 401

    # Because API keys are hashed, loop through users to find match
    this_user = None
    for user in User.query.all():
        if check_password_hash(user.api_key_hash, api_key):
            this_user = user
            break
        
    if not this_user:
        return jsonify({"error": "Forbidden"}), 403

    # Extract and validate the incoming sensor data
    try:
        data = request.json
        pm1 = float(data.get('pm1'))
        pm10 = float(data.get('pm10'))
        pm25 = float(data.get('pm25'))
        lat = float(data.get('latitude'))
        lng = float(data.get('longitude'))

    except ValueError:
        return jsonify({"error": "Bad Request"}), 400

    # Save the new reading to the database
    new_reading = Reading(pm1=pm1, pm10=pm10, pm25=pm25, source="Kit", user_id=this_user.id)
    db.session.add(new_reading)

    # Update user's location coordinates
    if lat and lng:
        this_user.latitude = float(lat)
        this_user.longitude = float(lng)
    
    db.session.commit()

    return jsonify({'status': 'success', 'message': 'Reading saved', 'id': new_reading.id}), 201

@main.route("/aqi/coords")
def get_aqi_by_coords():
    """Receive lat/lng from the map and query OpenAQ by proximity"""

    lat_str = request.args.get("lat")
    lng_str = request.args.get("lng")
    radius = request.args.get("radius", 2500) 

    if not lat_str or not lng_str:
        return jsonify({"error": "Missing lat/lng parameters"}), 400

    lat = float(lat_str)
    lng = float(lng_str)

    # Check cache: look for a recent request for these coordinates to prevent rate limits
    cutoff = datetime.now() - timedelta(hours=24)
    existing_cache = OpenAQCache.query.filter(
        OpenAQCache.latitude == lat,
        OpenAQCache.longitude == lng,
        OpenAQCache.timestamp >= cutoff,
    ).first()

    if existing_cache:
        return jsonify({"source": "cache", "data": existing_cache.data})

    # Fetch API: if no cache exists, query the OpenAQ API
    url = "https://api.openaq.org/v3/locations"
    headers = {"X-API-Key": OPENAQ_API_KEY}
    params = {
        "coordinates": f"{lat},{lng}",
        "radius": radius,
        "limit": 1
    }

    response = requests.get(url, headers=headers, params=params)

    if response.status_code != 200:
        return jsonify({"error": "Failed to fetch locations"}), response.status_code

    locations = response.json().get("results", [])

    # Fetch latest: OpenAQ locations return metadata, so the latest readings are fetched 
    for loc in locations: 
        latest_url = f"https://api.openaq.org/v3/locations/{loc['id']}/latest"
        latest_response = requests.get(latest_url, headers=headers)

        if latest_response.status_code == 200:
            readings = latest_response.json().get("results", [])
            print(f"Location {loc['id']} ({loc['name']}): {len(readings)} readings")
            for r in readings:
                print(f"  - {r.get('value')} at {r.get('datetime', {}).get('utc')}")
            loc["latest_measurements"] = readings
        else:
            loc["latest_measurements"] = []

        # Save cache: store API response as a JSON string into PostgreSQL
        data_to_cache = json.dumps(locations)
        new_cache = OpenAQCache(latitude=lat, longitude=lng, data=data_to_cache)
        
        db.session.add(new_cache)
        db.session.commit()
               
    return jsonify({"source": "api", "results": locations})

@main.route("/api/trends-data")
@login_required
def trends():
    """Fetches data for Chart.js frontend."""

    # Fetch newest 100 readings (descending order)
    readings = Reading.query.filter_by(user_id=current_user.id).order_by(Reading.timestamp.desc()).limit(100).all()

    # Reverse the list so the chart is chronological
    readings.reverse()

    chart_data = {"labels": [], "pm1": [], "pm25": [], "pm10": []}

    for reading in readings:
        chart_data["labels"].append(reading.timestamp.isoformat())
        chart_data["pm1"].append(reading.pm1)
        chart_data["pm25"].append(reading.pm25)
        chart_data["pm10"].append(reading.pm10)

    return jsonify(chart_data)



    

