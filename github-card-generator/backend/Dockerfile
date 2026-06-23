# Use Python 3.12 slim for a small image size
FROM python:3.12-slim

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set the working directory
WORKDIR /app

# Copy requirements and install dependencies
# We use --system to install into the container's global python environment
COPY requirements.txt .
RUN uv pip install --no-cache -r requirements.txt --system

# Copy the rest of the source code
COPY . .

# Expose the backend port
EXPOSE 8080

# Run the FastAPI app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
