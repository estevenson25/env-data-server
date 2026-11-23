from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, UTC

# intialising db, so it can be imported by other files
db = SQLAlchemy()

# Table 1: User
# UserMixin is a helper from Flask-Login that gives built in methods
# e.g is_authenticated(), to check if a user is logged in
class User(UserMixin, db.Model):
    # db.Column defines a column in database table
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    # for Raspberry Pi, a random string will be generated 
    api_key_hash = db.Column(db.String(256), unique=True, nullable=True)

    # create relationship that one user can have many readings
    # 'backref' creates virtual column on table called 'owner that lets you do 'reading.owner.username'
    readings = db.relationship('Reading', backref='owner', lazy=True)

# Table 2: Reading
class Reading(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))

    # readings from PMS5003, nullable=False, means no empty readings
    pm1 = db.Column(db.Float, nullable=False)
    pm25 = db.Column(db.Float, nullable=False)
    pm10 = db.Column(db.Float, nullable=False)

    # source means whether the readings came from global API data or local kit
    source = db.Column(db.String(20), default='Kit')

    # links reading to id of user table, so we know which kit sent the data
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# Table 3: Caching OpenAQ requests
class OpenAQCache(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    data = db.Column(db.Text, nullable=False)

    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))