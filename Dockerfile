# Use official Python 3.11 slim image for a smaller footprint
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set working directory
WORKDIR /code

# Install system dependencies required for psycopg2 and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt /code/requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# Copy all project files to the working directory
COPY . /code/

# Create uploads directory and set permissions (required for Hugging Face Spaces)
RUN mkdir -p /code/uploads && chmod 777 /code/uploads

# Expose the port Hugging Face Spaces expects
EXPOSE 7860

# Run uvicorn on port 7860
# Entry point points to the app instance in app/main.py
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
