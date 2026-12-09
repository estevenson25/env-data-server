"""
aqi_calc.py

This module calculates the Air Quality Index (AQI) status based on 
concentration levels, using the official EPA breakpoints.
"""
# AQI Breakpoints acording to United States Environmental Protection Agency 2024
# https://aqs.epa.gov/aqsweb/documents/codetables/aqi_breakpoints.html

# For reference
EPA_dictionary = {
        "Good": "green",
        "Moderate": "FFD700",
        "Unhealthy for Sensitive Groups": "orange",
        "Unhealthy": "red",
        "Very Unhealthy": "purple",
        "Hazardous": "maroon"
}

def get_aqi_status(pm25):
    """Returns the AQI status and corresponding color based on PM2.5 levels"""
    if pm25 <= 9.0:
        return {"status": "Good", "color": "green"}
    elif pm25 <= 35.4:
        return {"status": "Moderate", "color": "#FFD700"}
    elif pm25 <= 55.4:
        return {"status": "Unhealthy for Sensitive Groups", "color": "orange"}
    elif pm25 <= 125.4:
        return {"status": "Unhealthy", "color": "red"}
    elif pm25 <= 225.4:
        return {"status": "Very Unhealthy", "color": "purple"}
    else:
        return {"status": "Hazardous", "color": "maroon"}
            
        

