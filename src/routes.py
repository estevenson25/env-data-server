from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from .models import db, User, Reading, OpenAQCache
import requests
import os
import secrets
from datetime import datetime, UTC, timedelta

OPENAQ_API_KEY = os.environ.get("OPENAQ_API_KEY")

main = Blueprint('main', __name__)

# API KEY FUNCTION
def generate_api_key():

    # generate key for user viewing
    raw_key = f"kit_{secrets.token_urlsafe(24)}"

    # hash the key for database
    key_hash = generate_password_hash(raw_key, method='pbkdf2:sha256')

    # return both. Raw key is shown to user once and hash goes into database
    return raw_key, key_hash

# ROUTES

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

        new_api_key = generate_api_key()
        new_user = User(username=username, password_hash=generate_password_hash(password, method='pbkdf2:sha256'), api_key_hash=new_api_key[1])

        db.session.add(new_user)
        db.session.commit()

        return f"User {username} created! This is your API key: {new_api_key[0]}<br> WRITE THIS DOWN, YOU WILL NOT HAVE ACCESS TO THIS AGAIN<br> <a href='/login'>Login Here</a>"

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
    logout_user()
    return redirect(url_for('main.home'))

@main.route("/map")
def map_page():
    """Serves map functionality for global data"""
    return render_template("map.html")

@main.route("/trends")
@login_required
def trends_page():
    return render_template("trends.html")

# API 
@main.route("/aqi/coords")
def get_aqi_by_coords():
    """Receive lat/lng from the map and query OpenAQ by proximity"""

    lat_str = request.args.get("lat")
    lng_str = request.args.get("lng")
    radius = request.args.get("radius", 2500) # 25000 meters, max 250km?

    if not lat_str or not lng_str:
        return jsonify({"error": "Missing lat/lng parameters"}), 400

    lat = float(lat_str)
    lng = float(lng_str)

    cutoff = datetime.now() - timedelta(hours=24)
    existing_cache = OpenAQCache.query.filter(
        OpenAQCache.latitude == lat,
        OpenAQCache.longitude == lng,
        OpenAQCache.timestamp >= cutoff,
    ).first()

    if existing_cache:
        return jsonify({"source": "cache", "data": existing_cache.data})
    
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

        import json
        data_to_cache = json.dumps(locations)
        new_cache = OpenAQCache(latitude=lat, longitude=lng, data=data_to_cache)
        db.session.add(new_cache)
        db.session.commit()
               
    return jsonify({"source": "api", "results": locations})

@main.route("/api/upload", methods=['POST'])
def upload():
    api_key = request.headers.get('Authorization')
    if not api_key:
        return jsonify({"error": "Unauthorized"}), 401
    this_user = None
    for user in User.query.all():
        if check_password_hash(user.api_key_hash, api_key):
            this_user = user
            break
    if not this_user:
        return jsonify({"error": "Forbidden"}), 403

    try:
        data = request.json
        pm1 = float(data.get('pm1'))
        pm10 = float(data.get('pm10'))
        pm25 = float(data.get('pm25'))

    except ValueError:
        return jsonify({"error": "Bad Request"}), 400

    new_reading = Reading(pm1=pm1, pm10=pm10, pm25=pm25, source="Kit", user_id=this_user.id)
    db.session.add(new_reading)
    db.session.commit()

    return jsonify({'status': 'success', 'message': 'Reading saved', 'id': new_reading.id}), 201


@main.route("/dashboard")
@login_required
def dashboard():
    """A protected page that only logged in users can see"""
    # Get the users most recent reading from sensor
    is_online = False
    latest_reading = Reading.query.filter_by(user_id=current_user.id).order_by(Reading.timestamp.desc()).first()
    if latest_reading:
        now = datetime.now(UTC)
        ts = latest_reading.timestamp
        if (now - ts).total_seconds() < 120:
            is_online = True

    return render_template('dashboard.html', user=current_user, reading=latest_reading, is_online=is_online)

@main.route("/api/trends-data")
@login_required
def trends():

    readings = Reading.query.filter_by(user_id=current_user.id).order_by(Reading.timestamp.desc()).limit(100).all()
    readings.reverse()

    chart_data = {"labels": [], "pm1": [], "pm25": [], "pm10": []}

    for reading in readings:
        chart_data["labels"].append(reading.timestamp.isoformat())
        chart_data["pm1"].append(reading.pm1)
        chart_data["pm25"].append(reading.pm25)
        chart_data["pm10"].append(reading.pm10)

    return jsonify(chart_data)



    

