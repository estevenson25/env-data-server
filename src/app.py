"""
app.py

The entry point for the Flask application.
It imports the app factory, creates the app and runs the developments server.
"""

# Local application imports
from . import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0')
