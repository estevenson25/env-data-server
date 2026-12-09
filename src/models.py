"""
models.py

This module contains all database models for the application.
It defines each schema for storing user data
"""

# Standard library imports
from datetime import datetime, UTC

# Third-part imports
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

# Intialise the database object so it can be imported by other files
db = SQLAlchemy()

# ---------------------------------------------------------
# DATABASE MODELS
# ---------------------------------------------------------

# Table 1: User
# UserMixin is a helper from Flask-Login that gives built in methods
# e.g is_authenticated(), to check if a user is logged in
class User(UserMixin, db.Model):
    # db.Column defines a column in database table
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    # For Raspberry Pi, a random string is generates and hashed for secruite
    api_key_hash = db.Column(db.String(256), unique=True, nullable=True)
    
    # Location coordinates updated using Wi-Fi geolocation
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    
    # Create a relationship where one user can have many readings.
    # 'backref' creates virtual column on table called 'owner' 
    # that lets you do 'reading.owner.username'
    readings = db.relationship('Reading', backref='owner', lazy=True)

# Table 2: Reading
# Stores the raw, 6-second data sent directly from local hardware
class Reading(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # Stored in UTC to maintain global consistency in different timezones
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))

    # Readings from PMS5003, nullable=False, means no empty readings
    pm1 = db.Column(db.Float, nullable=False)
    pm25 = db.Column(db.Float, nullable=False)
    pm10 = db.Column(db.Float, nullable=False)

    # Indicates where the reading came from. 
    # Global API data or local kit
    source = db.Column(db.String(20), default='Kit')

    # Links reading to id of user, so we know which kit sent the data
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# Table 3: Caching OpenAQ requests
# Protects OpenAQ rate limits by storing recent lookups
class OpenAQCache(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # Coordinates act as the cache key
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    # Raw JSON response from OpenAQ API stored as text
    data = db.Column(db.Text, nullable=False)

    # Timestamp used to invalidate cache after set period
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))

# Table 4 - Aggregating sensor readings
# Creates hourly summaries of data to prevent database bloat over time
class HourlyReading(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
   
   # Calculated stats for each pollutant
    avg_pm1 = db.Column(db.Float, nullable=False)
    min_pm1 = db.Column(db.Float, nullable=False)
    max_pm1 = db.Column(db.Float, nullable=False)
    avg_pm10 = db.Column(db.Float, nullable=False)
    min_pm10 = db.Column(db.Float, nullable=False)
    max_pm10 = db.Column(db.Float, nullable=False)
    avg_pm25 = db.Column(db.Float, nullable=False)
    min_pm25 = db.Column(db.Float, nullable=False)
    max_pm25 = db.Column(db.Float, nullable=False)
