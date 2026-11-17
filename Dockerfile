# Start with a lightweight version of linux with Python 3.11 installed
# Docker pulls a premade base
FROM python:3.11-slim

# Create a folder inside the container called /app and make it our working directory
# This will be the main working base inside the container
WORKDIR /app

# Copy ONLY the requirements.txt file from your computer into the container's /app folder
# This is done before copying the rest of the code so Docker can cache this step
COPY requirements.txt .

# Run the pip install command inside the container to install Flask, requests, etc
# COPY requirements.txt first, if there are changes to Python code later, a re-download won't be needed
RUN pip install --no-cache-dir -r requirements.txt

# Copy everything else from current folder (src folder, tests, etc.) into the container
COPY . .

# Move into the src folder inside the container, where app.py lives
WORKDIR /app/src

# This is the command that runs when the container starts
# We use --host=0.0.0.0 to tell Flask to listen to traffic from outside the container
CMD ["flask", "run", "--host=0.0.0.0"]
