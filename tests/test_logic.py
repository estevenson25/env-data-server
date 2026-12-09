"""
test_logic.py

This module contains automated tests for the core application logic.
It tests the AQI calculator boundaries and verifies that the API 
provisioning endpoint correctly handles invalid users.
"""

import pytest
from src.aqi_calc import get_aqi_status

# ---------------------------------------------------------
# UNIT TESTS: AQI Calculator
# ---------------------------------------------------------

def test_aqi_good():
    """Verifies that low PM2.5 values return a 'Good' status."""
    result = get_aqi_status(5.0)
    assert result["status"] == "Good"
    assert result["color"] == "green"

def test_aqi_moderate():
    """Verifies that moderate PM2.5 values return a 'Moderate' status."""
    result = get_aqi_status(20.0)
    assert result["status"] == "Moderate"

def test_aqi_unhealthy():
    """Verifies that high PM2.5 values return an 'Unhealthy' status."""
    result = get_aqi_status(100.0)
    assert result["status"] == "Unhealthy"

# ---------------------------------------------------------
# INTEGRATION TESTS: API Routes
# ---------------------------------------------------------

def test_api_provision_invalid_user():
    """Verifies that provisioning with a fake username returns a 404."""
    from src import create_app

    # Create a temporary app with it'sown SQLite databse
    # so the test does not touch current database
    app = create_app()
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    client = app.test_client()

    # Attempt to provision with non-existing user
    response = client.post('/api/provision', json={"username": "does_not_exist_123"})
    
    # ASsert that the server reject the request
    assert response.status_code == 404