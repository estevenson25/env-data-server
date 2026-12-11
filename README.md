# Localized Environmental Data Server (AQI Kit)

A fully containerized IoT ecosystem for generating, storing, and visualizing local air quality data. Built for CSP-300 at DigiPen Institute of Technology.

## Project Overview

This project addresses the fragility of centralized environmental data. When public APIs go offline due to political or budget changes, communities are left without critical air quality information. 

To solve this, the **AQI Kit** consists of two parts:
1. **The Server (Docker):** A Flask web application, PostgreSQL database, and background data aggregator.
2. **The Kit (Raspberry Pi):** A hardware edge device with a PMS5003 particulate sensor. It uses a captive portal for zero-touch Wi-Fi provisioning, Google's Geolocation API for location tracking, and securely transmits data to the server.

## Tech Stack

*   **Backend:** Python, Flask, SQLAlchemy, APScheduler
*   **Frontend:** HTML/CSS, JavaScript, Leaflet.js, Chart.js, OpenStreetMap
*   **Database:** PostgreSQL
*   **Infrastructure:** Docker, Docker Compose
*   **Edge Device:** Raspberry Pi 4, PMS5003 Sensor, NetworkManager
*   **Testing:** Pytest

## How to Run the Server

### 1. Prerequisites
*   Docker Desktop installed and running.
*   An OpenAQ API Key (Free at [explore.openaq.org](https://explore.openaq.org)).
*   A Google Cloud API Key (with the Geolocation API enabled).

### 2. Setup
Clone the repository:
```
git clone https://github.com/estevenson25/env-data-server.git
cd env-data-server
```

* Create a `.env` file in the root directory (use `.env.example` as a template):
```
SECRET_KEY=your_random_secret_string_here
OPENAQ_API_KEY=your_openaq_key_here
DATABASE_URL=postgresql://aqi_user:aqi_password@db:5432/aqi_db
```

### 3. Run the Containers
```
docker compose up --build -d
```
The web app will be available at http://localhost:5000.
(Note: pgAdmin is also running at http://localhost:5050 for database management).

### 4. Running Data Aggregation
To manually aggregate raw 6-second sensor data into hourly summaries (Min, Max, Avg), run:
```
docker exec -it env-data-server-web-1 flask aggregate
```

### 5. Running Tests
To run the automated Pytest suite (AQI logic & API auth):
```
docker exec -w //app -it env-data-server-web-1 pytest tests/
```

## How to Run the Hardware Kit
Hardware Setup
Wire the PMS5003 sensor to the Raspberry Pi:

- Sensor VCC -> Pi 5V (Pin 2)
- Sensor GND -> Pi GND (Pin 6)
- Sensor TX -> Pi RX (GPIO 15 / Pin 10)
- Sensor RX -> Pi TX (GPIO 14 / Pin 8)

## Software Setup

* Copy the files from the edge_device folder to your Raspberry Pi.

* Ensure you have the required packages installed:
```
sudo apt install python3-flask python3-requests python3-dotenv python3-serial
```

* Create a `.env` file on the Pi for the Google Geolocation key:
```
GOOGLE_API_KEY=your_google_key_here
```

* Provisioning (The Captive Portal)
- Plug the Pi into power.
- On your phone, connect to the Wi-Fi network AQI-Kit_Setup (Password: password).
- The captive portal should pop up automatically. If not, go to http://neverssl.com or http://10.42.0.1.
- Enter your Home Wi-Fi Name, Password, and the Username you registered on the web app.
- The Pi will connect, fetch its API key, and start sending data!

## Project Structure
```
env-data-server/
├── src/                 # Flask backend (routes, models, aqi_calc, aggregate)
├── tests/               # Pytest automated tests
├── edge_device/         # Raspberry Pi scripts (sender.py, portal.py, boot.py)
├── Dockerfile           # Container definition
├── docker-compose.yml   # Multi-container orchestration
├── requirements.txt     # Python dependencies
└── README.md
└── README.md
```
## License & Credits
This project is licensed under the MIT License. See LICENSE for details.
For a full list of third-party attributions, see LICENSES.txt.
