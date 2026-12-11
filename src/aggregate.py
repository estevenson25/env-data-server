"""
aggregate.py

This module handles the aggregation of raw sensor data.
It groups the 6-second readings into hourly summaries (average, min, max) 
to prevent database bloat and is registered as a custom Flask CLI command.
"""

# Standard library imports
from datetime import datetime, timedelta, UTC

# Third-part imports
import click
from sqlalchemy import func
from apscheduler.schedulers.background import BackgroundScheduler

# Local application imports
from .models import db, Reading, HourlyReading

def run_aggregation(app):
    """Groups yesterday's readings into hourly summaries."""
    print("Starting data aggregation...")

    with app.app_context():

        # Calculate time for yesterday and grab all of the readings
        yesterday = datetime.now(UTC) - timedelta(days=1)
        readings = Reading.query.filter(Reading.timestamp >= yesterday).all()

        if not readings:
            print("No data")
            return

        # Group readings by the hour
        hourly_groups = {}
        for reading in readings:
            hour = reading.timestamp.hour
            if hour not in hourly_groups:
                hourly_groups[hour] = []
            hourly_groups[hour].append(reading)

        # Calculate the stats and save to database
        for hour, group in hourly_groups.items():
            print(f"Processing hour: {hour}:00 - {len(group)} readings")

            # Extracting lists of pm values
            pm1_values = [reading.pm1 for reading in group]
            pm10_values = [reading.pm10 for reading in group]
            pm25_values = [reading.pm25 for reading in group]

            # Calculate the averages
            avg_pm1 = sum(pm1_values) / len(pm1_values)
            avg_pm10 = sum(pm10_values) / len(pm10_values)
            avg_pm25 = sum(pm25_values) / len(pm25_values)

            # Get user_id from first reading in group
            user_id = group[0].user_id

            # Create new object for hourly reading
            new_hourly = HourlyReading(
                timestamp=datetime.now(UTC).replace(hour=hour, minute=0, second=0, microsecond=0),
                user_id=user_id,
                avg_pm1=avg_pm1,
                min_pm1=min(pm1_values),
                max_pm1=max(pm1_values),
                avg_pm10=avg_pm10,
                min_pm10=min(pm10_values),
                max_pm10=max(pm10_values),
                avg_pm25=avg_pm25,
                min_pm25=min(pm25_values),
                max_pm25=max(pm25_values)
            )
            db.session.add(new_hourly)

        db.session.commit()
        print(f"Successfully aggregated {len(hourly_groups)} hours of data.")

        # After aggregating, delete raw data to prevent bloat
        cutoff_date = datetime.now(UTC) - timedelta(days=1)
        deleted_count = Reading.query.filter(Reading.timestamp < cutoff_date).delete()
        db.session.commit()

        print(f"Deleted {deleted_count} readings older than yesterday")

def start_scheduler(app):
    """Starts the background scheduler to run aggregation daily."""
    scheduler = BackgroundScheduler()

    # Pass the app instance into the job
    scheduler.add_job(func=run_aggregation, args=[app], trigger="cron", hour="0", minute="0")
    scheduler.start()
    print("Background scheduler started.")

@click.command('aggregate')
def aggregate_command():
    """Run the hourly data aggregation."""
    from . import create_app
    app = create_app()
    run_aggregation()

def init_app(app):
    """Registers the aggregation command with Flask CLI."""
    app.cli.add_command(aggregate_command)