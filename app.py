import streamlit as st
import psutil
import pandas as pd
import time
from datetime import datetime
from collections import deque

# --- Helper Functions ---
def get_network_stats(interface):
    """
    Retrieves the network I/O stats for a specific interface.
    Returns (bytes_sent, bytes_received) or (None, None) if interface not found.
    """
    try:
        # Get stats for all interfaces
        all_stats = psutil.net_io_counters(pernic=True)
        
        if interface in all_stats:
            stats = all_stats[interface]
            return stats.bytes_sent, stats.bytes_recv
        else:
            return None, None
    except Exception as e:
        st.error(f"Error getting network stats: {e}")
        return None, None

def get_available_interfaces():
    """Returns a list of available network interface names."""
    try:
        return list(psutil.net_io_counters(pernic=True).keys())
    except Exception:
        return []

# --- Page Setup ---
st.set_page_config(
    page_title="Real-Time Network Monitor",
    page_icon="🛜",
    layout="wide"
)

st.title("🛜 Real-Time Network Monitor")

# --- Interface Selection ---
available_interfaces = get_available_interfaces()
if not available_interfaces:
    st.error("No network interfaces found.")
    st.stop()

# --- NEW: Check for tailscale0 ---
tailscale_present = 'tailscale0' in available_interfaces
# --- END NEW ---

# Try to find a sensible default interface
default_interface = None
common_interfaces = ['enp2s0', 'en0', 'eth0', 'Wi-Fi']
for iface in common_interfaces:
    if iface in available_interfaces:
        default_interface = iface
        break

# If no common interface is found, just use the first one
if default_interface is None:
    default_interface = available_interfaces[0]

default_index = available_interfaces.index(default_interface)

# Create the selectbox for the interface
selected_interface = st.selectbox(
    "Monitoring Network Interface",
    options=available_interfaces,
    index=default_index
)
# --- End of Interface Selection ---


# --- User Controls (Sidebar) ---
st.sidebar.title("Controls")

# Add a number input to control the graph's history length
max_points = st.sidebar.number_input(
    "Graph History Length (data points)",
    min_value=10,
    max_value=1000,
    value=100,  # Default value
    step=10,
    help="Set the maximum number of data points to display on the chart."
)

# Add a slider to control the update rate
update_rate = st.sidebar.slider(
    "Update Rate (seconds)",
    min_value=0.1,
    max_value=5.0,
    value=0.5,  # Default value
    step=0.1,
    help="Set how frequently the app fetches new data and updates the chart."
)

# Add a slider to control the smoothing window
smoothing_window = st.sidebar.slider(
    "Smoothing Window",
    min_value=1,  # 1 means no smoothing
    max_value=30,
    value=5,  # Default to a 5-point moving average
    step=1,
    help="Set the window for a rolling average to smooth the graph. 1 = no smoothing."
)

# Add color pickers for the lines
col_color1, col_color2 = st.sidebar.columns(2)
sent_color = col_color1.color_picker("Sent Line", value="#5895ef")
recv_color = col_color2.color_picker("Received Line", value="#1b68e4")

# --- NEW: Tailscale Controls ---
subtract_tailscale = False # Default to False
if tailscale_present:
    st.sidebar.subheader("Tailscale")
    subtract_tailscale = st.sidebar.checkbox(
        "Subtract tailscale0 traffic",
        value=False,
        help="Subtracts data from the 'tailscale0' interface from the totals."
    )
# --- END NEW ---


# --- Main App Layout ---
st.subheader("Current Bandwidth")
col_curr1, col_curr2 = st.columns(2)
current_sent_display = col_curr1.empty()
current_recv_display = col_curr2.empty()

st.subheader("Total Data Transferred")
col_total1, col_total2 = st.columns(2)
total_sent_display = col_total1.empty()
total_recv_display = col_total2.empty()

st.subheader("Live Network Speed (MB/s)")
chart_element = st.line_chart()

# --- Initialization ---
# Re-initialize stats if the interface, max_points, or tailscale toggle changes
if 'monitoring_interface' not in st.session_state or \
   st.session_state.monitoring_interface != selected_interface or \
   'max_points' not in st.session_state or \
   st.session_state.max_points != max_points or \
   'subtract_tailscale' not in st.session_state or \
   st.session_state.subtract_tailscale != subtract_tailscale: # <-- NEW CHECK
    
    # Get initial stats for the *selected* interface
    main_sent, main_recv = get_network_stats(selected_interface)
    
    if main_sent is None:
        st.error(f"Interface '{selected_interface}' not found or error reading stats.")
        st.stop()
        
    # --- NEW: Get tailscale stats if requested ---
    ts_sent, ts_recv = 0, 0
    if subtract_tailscale:
        ts_sent, ts_recv = get_network_stats('tailscale0')
        ts_sent = ts_sent or 0 # Handle if interface disappears
        ts_recv = ts_recv or 0
    
    # Calculate the adjusted initial stats
    initial_sent = main_sent - ts_sent
    initial_recv = main_recv - ts_recv
    # --- END NEW ---
        
    # **** PERFORMANCE CHANGE ****
    # Use deques with a max length for efficient data storage and rotation.
    st.session_state.timestamps = deque(maxlen=max_points)
    st.session_state.sent_speeds = deque(maxlen=max_points)
    st.session_state.recv_speeds = deque(maxlen=max_points)
    # **************************
    
    st.session_state.last_stats = {
        'bytes_sent': initial_sent, # Now stores the adjusted value
        'bytes_recv': initial_recv, # Now stores the adjusted value
        'time': time.time()
    }
    st.session_state.monitoring_interface = selected_interface
    st.session_state.max_points = max_points 
    st.session_state.subtract_tailscale = subtract_tailscale # Store toggle state

    # Initialize/reset display metrics
    current_sent_display.metric("Current Sent", "0.00 MB/s")
    current_recv_display.metric("Current Received", "0.00 MB/s")
    # These metrics now correctly use the (potentially) adjusted initial values
    total_sent_display.metric("Total Data Sent", f"{initial_sent / (1024**3):.2f} GB")
    total_recv_display.metric("Total Data Received", f"{initial_recv / (1024**3):.2f} GB")


plot_data = pd.DataFrame()
# --- Real-Time Update Loop ---
while True:
    # Get current stats for the *selected* interface
    main_sent, main_recv = get_network_stats(selected_interface)
    current_time = time.time()

    if main_sent is None or main_recv is None:
        # Stop the app if the interface disappears
        st.error(f"Interface '{selected_interface}' lost. Stopping.")
        break
    
    # --- NEW: Get tailscale stats if requested ---
    ts_sent, ts_recv = 0, 0
    if subtract_tailscale:
        ts_sent, ts_recv = get_network_stats('tailscale0')
        ts_sent = ts_sent or 0 # Handle if interface disappears mid-run
        ts_recv = ts_recv or 0

    # Calculate the adjusted current total stats
    current_sent = main_sent - ts_sent
    current_recv = main_recv - ts_recv
    # --- END NEW ---

    # Calculate time delta
    time_delta = current_time - st.session_state.last_stats['time']
    
    if time_delta > 0:
        # Calculate bytes delta (based on adjusted values)
        sent_delta = current_sent - st.session_state.last_stats['bytes_sent']
        recv_delta = current_recv - st.session_state.last_stats['bytes_recv']

        # Calculate speed (bytes per second) and convert to MB/s
        sent_speed_mbps = (sent_delta / time_delta) / (1024 * 1024)
        recv_speed_mbps = (recv_delta / time_delta) / (1024 * 1024)

        # Get current timestamp for the chart
        now = datetime.now()

        # **** PERFORMANCE CHANGE ****
        # Append new data to the deques. This is very fast.
        st.session_state.timestamps.append(now)
        st.session_state.sent_speeds.append(sent_speed_mbps)
        st.session_state.recv_speeds.append(recv_speed_mbps)
        # **************************

        # --- Update UI Elements (now uses adjusted values) ---
        current_recv_display.metric("Current Received", f"{recv_speed_mbps:.2f} MB/s")
        current_sent_display.metric("Current Sent", f"{sent_speed_mbps:.2f} MB/s")

        total_recv_display.metric("Total Data Received", f"{current_recv / (1024**3):.2f} GB")
        total_sent_display.metric("Total Data Sent", f"{current_sent / (1024**3):.2f} GB")

        # --- Create Plot Data (with Smoothing) ---
        
        # **** PERFORMANCE CHANGE ****
        plot_data = pd.DataFrame({
            "Time": st.session_state.timestamps,
            "Sent (MB/s)": st.session_state.sent_speeds,
            "Received (MB/s)": st.session_state.recv_speeds
        })
        # **************************

        # Apply rolling average based on the slider
        if smoothing_window > 1 and len(plot_data) > 1:
            plot_data['Sent (MB/s)'] = plot_data['Sent (MB/s)'].rolling(
                window=smoothing_window, min_periods=1
            ).mean()
            plot_data['Received (MB/s)'] = plot_data['Received (MB/s)'].rolling(
                window=smoothing_window, min_periods=1
            ).mean()
            
        plot_data_indexed = plot_data.set_index("Time")
        chart_element.line_chart(
            plot_data_indexed,
            y=["Sent (MB/s)", "Received (MB/s)"],
            color=[sent_color, recv_color]
        )

        # Update last stats for the next iteration (with adjusted values)
        st.session_state.last_stats = {
            'bytes_sent': current_sent,
            'bytes_recv': current_recv,
            'time': current_time
        }
    
    # Sleep for the user-defined update rate
    time.sleep(update_rate)