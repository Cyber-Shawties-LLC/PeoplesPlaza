# Use slim Python base
FROM python:3.10-slim

# Set working directory
WORKDIR /code

# Prevent .pyc files + enable live logging
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python dependencies
# Copy only the requirements file first to optimize Docker caching
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy all necessary directories and files
# This ensures data, config, and source code are available
COPY app/ ./app/
COPY data/ ./data/
COPY models/ ./models/
COPY .env ./.env
COPY README.md ./README.md

# Expose port 8000 for FastAPI
EXPOSE 8000

# Start the app with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]