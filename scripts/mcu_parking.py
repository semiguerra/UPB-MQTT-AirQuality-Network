from mqttclient import *
from time import *
from gpio import *

# --- MQTT TOPICS ---
BROKER_IP = "192.168.10.10"
AIR_TOPIC = "upb/air/parking"
STATUS_TOPIC = "upb/parking/status"

# --- GLOBAL DATA BUFFER ---
ac_ppm = 0
regie_ppm = 0
# POLICY: If the average air quality of the campus exceeds 1200 PPM, 
# new vehicles are restricted from entering
CAMPUS_LIMIT_PPM = 1200 

is_mqtt_ready = False

def my_on_connect_handler(status, description, packet):
    global is_mqtt_ready
    if status == "Success": is_mqtt_ready = True

def handle_incoming_telemetry(status, description, packet):
    """
    Asynchronous handler to process real-time data from other faculties.
    Safely handles empty or invalid payloads to prevent script crashes.
    """
    global ac_ppm, regie_ppm
    topic = packet.get("topic")
    raw_payload = packet.get("payload")
    
    # --- VALIDATION LOGIC ---
    # We check if the payload is empty, None, or invalid before converting to int
    if raw_payload is None or raw_payload == "" or str(raw_payload) == "NaN":
        payload = 0
    else:
        try:
            payload = int(raw_payload)
        except:
            payload = 0 # Default to 0 if conversion fails
    
    # Update global variables based on topic
    if topic == "upb/air/ac":
        ac_ppm = payload
        print("MQTT Update [AC]: " + str(ac_ppm) + " PPM")
    elif topic == "upb/air/regie":
        regie_ppm = payload
        print("MQTT Update [REGIE]: " + str(regie_ppm) + " PPM")

def connect_robustly():
    global is_mqtt_ready
    onConnect(my_on_connect_handler)
    sleep(5)
    connect(BROKER_IP, "", "")
    while not is_mqtt_ready:
        sleep(1)
        connect(BROKER_IP, "", "")

def main():
    init()
    onMessageReceived(handle_incoming_telemetry)
    connect_robustly()
    
    # Handshake delay before subscribing to remote topics
    sleep(3) 
    subscribe("upb/air/ac")
    subscribe("upb/air/regie")
    
    while True:
        # 1. LOCAL SENSING
        # Reading local PPM from the Parking sensor (Slot 0)
        raw_local = customRead(3)
        
        # Validamos si el valor es nulo, vacío o "NaN" antes de convertirlo
        if raw_local is None or raw_local == "" or str(raw_local) == "NaN": 
            local_ppm = 0
        else:
            try:
                # Convertimos el string recibido a un entero para poder sumarlo
                local_ppm = int(raw_local)
            except:
                # En caso de error de formato, volvemos a 0
                local_ppm = 0
        
        # 2. GLOBAL POLICY CALCULATION
        # Now all variables (ac_ppm, regie_ppm, local_ppm) are integers
        avg_campus_ppm = (ac_ppm + regie_ppm + local_ppm) / 3
        
        # Read PIR Motion Sensor on Digital Pin 0
        motion = digitalRead(0)
        
        # Determine if the Air Access Policy blocks the entry
        is_restricted = avg_campus_ppm > CAMPUS_LIMIT_PPM
        status_msg = "LOCKED" if is_restricted else "OPEN"
        
        # Inform the Broker and Dashboard about the gate state
        publish(STATUS_TOPIC, status_msg, 0)
        publish(AIR_TOPIC, str(local_ppm), 0)
        
        # 3. ACTUATOR & SECURITY LOGIC
        if is_restricted:
            digitalWrite(1, HIGH) # Red Alert LED
            customWrite(2, "0")   # Force Gate CLOSED
            setDeviceProperty(getName(), "value", 0) # API Status: Restricted
            print("POLICY LOCK: Average pollution too high (" + str(int(avg_campus_ppm)) + " PPM)")
        else:
            digitalWrite(1, LOW) # Normal Status
            
            if motion == HIGH:
                print("--- SENSOR: VEHICLE DETECTED. OPENING GATE ---")
                customWrite(2, "1") # Send '1' to trigger opening animation
                setDeviceProperty(getName(), "value", 1) # API Status: Open
                sleep(5) # Delay to allow the car to pass
            else:
                customWrite(2, "0") 
                setDeviceProperty(getName(), "value", 0)
        
        # High frequency polling (1s) to avoid missing motion sensor pulses
        sleep(1)

if __name__ == "__main__":
    main()