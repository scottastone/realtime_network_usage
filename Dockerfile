# Use an official Python runtime as a parent image
FROM python:3.13-slim

# Set the working directory in the container
WORKDIR /app
COPY requirements.txt .
COPY app.py .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 8501

# Run app.py when the container launches
# We use 0.0.0.0 to make it accessible from outside the container
CMD ["streamlit", "run", "app.py", "--server.port=8666", "--server.address=0.0.0.0"]
