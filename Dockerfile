FROM python:3.11-slim

WORKDIR /app

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Copy dependency definitions
COPY requirements.txt /app/requirements.txt

# Install dependencies (IMPORTANT)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY prism_aew /app/prism_aew
COPY scripts /app/scripts

EXPOSE 8000

