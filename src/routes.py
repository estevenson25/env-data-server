from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from .models import db, User, Reading
import requests
import os
from datetime import datetime

OPENAQ_API_KEY = os.environ.get("OPENAQ_API_KEY")

main = Blueprint('main', __name__)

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

        new_user = User(username=username, password_hash=generate_password_hash(password, method='pbkdf2:sha256'))

        db.session.add(new_user)
        db.session.commit()

        return f"User {username} created! <a href='/login'>Login Here</a>"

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

@main.route("/dashboard")
@login_required
def dashboard():
    """A protected page that only logged in users can see"""
    return f"<h1>Welcome {current_user.username}!</h1><p>This is your protected dashboard</p><a href='/logout'>Logout</a>"

@main.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.home'))

@main.route("/map")
def map_page():
    """Serves map functionality for global data"""
    return render_template("map.html")

# API 
@main.route("/aqi/coords")
def get_aqi_by_coords():
    """Receive lat/lng from the map and query OpenAQ by proximity"""

    lat = request.args.get("lat")
    lng = request.args.get("lng")
    radius = request.args.get("radius", 2500) # 25000 meters, max 250km?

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
               
    return jsonify({"results": locations})
