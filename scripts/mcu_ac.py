from mqttclient import *
from time import *
from gpio import *

# --- NETWORK & MQTT CONFIGURATION ---
# The .10 server is the backbone of the Smart Campus (Broker & Registration Server)
BROKER_IP = "192.168.10.10"
TOPIC = "upb/air/ac"

# --- GLOBAL STATE ---
# Flag used to pause execution until the MQTT Handshake is fully confirmed
is_mqtt_ready = False

def my_on_connect_handler(status, description, packet):
    """
    Official callback to handle the Broker's CONNACK response.
    Triggers 'is_mqtt_ready' only when Return Code 0 is received.
    """
    global is_mqtt_ready
    if status == "Success":
        print("MQTT EVENT: Connection confirmed by Broker (CONNACK Received)")
        is_mqtt_ready = True

def connect_robustly():
    """
    Manages the connection sequence, waiting for OSPF convergence before 
    sending the CONNECT packet to prevent immediate connection failures.
    """
    global is_mqtt_ready
    onConnect(my_on_connect_handler)
    
    print("Network: Waiting for OSPF routing convergence (Safe Delay)...")
    sleep(5) 
    
    print("MQTT: Sending CONNECT request to " + BROKER_IP)
    connect(BROKER_IP, "", "")
    
    wait_cycles = 0
    while not is_mqtt_ready:
        sleep(1)
        wait_cycles += 1
        if wait_cycles % 2 == 0:
            print("MQTT: Synchronizing Handshake... (" + str(wait_cycles) + "s)")
        
        # Resend CONNECT packet if 10 seconds pass without response (Timeout)
        if wait_cycles > 10:
            print("MQTT: Timeout reached. Resending CONNECT...")
            connect(BROKER_IP, "", "")
            wait_cycles = 0

def main():
    # Initialize MCU internal TCP stack and MQTT services
    init()
    
    # Block loop until the network is fully ready
    connect_robustly()
    print("Faculty AC Node: Online and Authorized.")
    
    while True:
        # 1. DIGITAL TELEMETRY ACQUISITION
        # We read the REAL PPM value directly from the Sensor's Slot 0
        # No more analogRead/Normalization needed
        ppm_level = customRead(0)
        
        if ppm_level is None: 
            ppm_level = 0 # Safety check for uninitialized slots
        
        # 2. MQTT DATA PUBLICATION
        # Sends the exact PPM string to the Broker for the SBC and Info-Point
        publish(TOPIC, str(ppm_level), 0)
        
        # 3. REGISTRATION SERVER SYNC (DASHBOARD FIX)
        # Directly updates the 'value' property used by the REST API on the .10 server
        setDeviceProperty(getName(), "value", ppm_level)
        
        print("Telemetry Update: " + str(ppm_level) + " PPM published to " + TOPIC)
        
        # Polling rate of 5 seconds to maintain network health
        sleep(5)

if __name__ == "__main__":
    main()