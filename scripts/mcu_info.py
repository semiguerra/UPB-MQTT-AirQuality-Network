from mqttclient import *
from time import *
from gpio import *

# MQTT Configuration
BROKER_IP = "192.168.10.10"

# Global variables to store the latest values from each building
ac_val = "0"
regie_val = "0"
# Global variable to store the parking entry status
parking_status = "WAIT..." 
# Timer to alternate screens automatically
display_timer = 0

# --- GLOBAL STATE ---
# Flag to track if the Broker has explicitly accepted the connection
is_mqtt_ready = False

def my_on_connect_handler(status, description, packet):
    """
    Callback function executed when the Broker sends a CONNACK (Return Code 0).
    This confirms the connection is actually established and authorized.
    """
    global is_mqtt_ready
    if status == "Success":
        print("MQTT Event: Broker Accepted Connection!")
        is_mqtt_ready = True

def connect_robustly():
    """
    Attempts to connect to the Broker while handling OSPF network delays.
    It waits for the actual 'Success' callback instead of assuming immediate connection.
    """
    global is_mqtt_ready
    
    # 1. Register the library's official callback
    # We use onConnect because onConnectionChange is not globally exported
    onConnect(my_on_connect_handler)
    
    print("System: Waiting for network convergence (OSPF/STP)...")
    sleep(5) 
    
    # 2. Send the initial connection request
    print("MQTT: Sending CONNECT request to " + BROKER_IP)
    connect(BROKER_IP, "", "")
    
    wait_cycles = 0
    # 3. Wait Loop: Blocks execution until the Broker responds with Success
    while not is_mqtt_ready:
        sleep(1)
        wait_cycles += 1
        
        # Visual feedback to know the script is alive waiting
        if wait_cycles % 2 == 0:
            print("MQTT: Waiting for Broker ACK... (" + str(wait_cycles) + "s)")
        
        # Timeout Protection: If no response in 10s, assume packet loss and retry
        if wait_cycles > 10:
            print("MQTT: Timeout. Resending CONNECT packet...")
            connect(BROKER_IP, "", "")
            wait_cycles = 0

# Callback function: Executed automatically when a message arrives from the Broker
def handle_message(status, description, packet):
    global ac_val, regie_val, parking_status
    
    topic = packet.get("topic")
    payload = packet.get("payload")
    
    # Debug print: This confirms the link is active and data is flowing
    print("NEW DATA ARRIVED -> Topic: " + str(topic) + " | Value: " + str(payload))
    
    if topic == "upb/air/ac":
        ac_val = payload
    elif topic == "upb/air/regie":
        regie_val = payload
    # Capture the parking status published by the Parking MCU
    elif topic == "upb/parking/status":
        parking_status = payload

def main():
    global display_timer
    # 1. Initialize the MQTT/TCP service stack
    init()
    
    # 2. Register the handler for incoming packets
    onMessageReceived(handle_message)
    
    print("Info-Point: Connecting to the Central Broker (192.168.10.10)...")
    
    # 3. Connect to the Broker
    connect_robustly()
    
    # 4. Critical Handshake Delay
    # We wait for the connection to fully stabilize before subscribing
    sleep(5) 
    
    # 5. Subscribe to the topics
    # We send the commands directly as the Broker logs confirmed they work
    subscribe("upb/air/ac")
    subscribe("upb/air/regie")
    # New subscription for the parking status topic
    subscribe("upb/parking/status") 
    
    print("Info-Point: Subscriptions sent. Monitoring network...")

    # 6. Main Execution Loop: LCD Display and Switch Logic
    while True:
        # Read Toggle Switch state (Digital Pin 2)
        switch_state = digitalRead(2)
        
        # Display Logic for the LCD (Digital Pin 1)
        # We alternate the display every 3 seconds to ensure readability
        if display_timer < 3:
            # SCREEN A: Air Quality Data
            if switch_state == HIGH:
                # Show Faculty AC data
                customWrite(0, "FACULTY AC:\n" + ac_val + " PPM")
            else:
                # Show Residences (Regie) data
                customWrite(0, "RESIDENCES:\n" + regie_val + " PPM")
        else:
            # SCREEN B: Parking Access Policy Status
            customWrite(0, "CAR ACCESS:\n" + parking_status)

        # Increment timer and reset every 6 seconds
        display_timer += 1
        if display_timer >= 6:
            display_timer = 0
            
        # 1-second refresh rate for the UI
        sleep(1)

if __name__ == "__main__":
    main()