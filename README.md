# Realtime Network Usage Monitor

This project provides a web-based real-time network usage monitor. It uses `psutil` to collect network statistics and displays them using a Flask web application.

## Features

*   Real-time display of network send and receive bytes.
*   Simple and intuitive web interface.
*   Dockerized for easy deployment.

## Getting Started

These instructions will get you a copy of the project up and running on your local machine for development and testing purposes.

### Prerequisites

*   Docker (recommended for easy setup)
*   Python 3.x (if running without Docker)
*   pip (if running without Docker)

### Installation and Running

#### Using Docker (Recommended)

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/scottastone/realtime_network_usage.git
    cd realtime_network_usage
    ```

2.  **Build the Docker image:**

    ```bash
    docker build -t realtime-network-usage .
    ```

3.  **Run the Docker container:**

    ```bash
    docker run -p 8666:8666 realtime-network-usage
    ```

    or use `docker-compose.yml`
    ```bash
    docker-compose up -d
    ```

    Open your web browser and navigate to `http://localhost:8666` to see the real-time network usage.

#### Running Locally (Without Docker)

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/scottastone/realtime_network_usage.git
    cd realtime_network_usage
    ```

2.  **Create a virtual environment (optional but recommended):**

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    ```

    or use `uv`

    ```bash 
    uv venv
    ```

3.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the Streamlit application:**

    ```bash
    streamlit run app.py --server.port=8666 
    ```
    