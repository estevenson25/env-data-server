import os
from dotenv import load_dotenv

# load environment variables from .env file
load_dotenv()

# create a class to hold configuration settings
class Config:
    # SECRET_KEY is used to cryptographically sign session cookies.
    # it needs to be a random string, this will later be in .env file
    SECRET_KEY = os.environ.get('SECRET_KEY', 'a-very-secret-key')

    # tell flask where to find the database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///app.db')

    # this turns off a Flas-SQLAlchemy feature that is not being used, saving memory
    SQLALCHEMY_TRACK_MODIFICATIONS = False