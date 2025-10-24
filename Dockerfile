# Use an official Python runtime as a base image
FROM python:3.10

# Set the working directory
WORKDIR /app

# Copy all files from the current directory into the container at /app
COPY . /app

# Ensure the templates directory is copied into the container
COPY templates /app/templates

# Install the Python dependencies specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Install PostgreSQL client dependencies to work with psycopg2
RUN apt-get update && apt-get install -y libpq-dev

# Make port 5000 available to the world outside this container
EXPOSE 5000

# Run backtester.py when the container launches
CMD ["python", "backtester.py"]