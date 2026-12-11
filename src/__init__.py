"""
__init__.py

This module initializes the Flask application using the App factory pattern.
It connects the database, sets up user authentication, registers routes
and created necessary database tables
"""

# Third-party imports
from flask import Flask
from flask_login import LoginManager

# Local applcation imports
from .config import Config
from .models import db, User

# Initialise Flask-Login to manage user sessions
login_manager = LoginManager()

def create_app():
    """Creates and configures the Flask application."""
    # Create the Flask app instance
    app = Flask(__name__)

    # Load the settings from config.py
    app.config.from_object(Config)

    # Connect the database to the app
    db.init_app(app)

    # Connect Flask-Login to the app
    login_manager.init_app(app)
   
    # If a user is not logged in and tries to access protected page, send here:
    login_manager.login_view = 'main.login'

    # Tell Flask-Login how to find user using their ID
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register routes
    from .routes import main
    app.register_blueprint(main)

    # Create the database tables if they don't already exist
    with app.app_context():
        db.create_all()

    # Register CLI commands
    from .aggregate import init_app as init_aggregate
    init_aggregate(app)

    # Start background scheduler for data aggregation
    from .aggregate import start_scheduler
    start_scheduler(app)

    return app