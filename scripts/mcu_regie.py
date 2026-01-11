from mqttclient import *
from time import *
from gpio import *

# --- MQTT & ACTUATOR CONFIGURATION ---
BROKER_IP = "192.168.10.10"
TOPIC = "upb/air/regie"

# THRESHOLD: 1000 PPM is the standard limit for healthy indoor air quality
# The fan activates immediately if the CO2 exceeds this value
FAN_THRESHOLD_PPM = 1000 

is_mqtt_ready = False

def my_on_connect_handler(status, description, packet):
    global is_mqtt_ready
    if status == "Success":
        is_mqtt_ready = True

def connect_robustly():
    global is_mqtt_ready
    onConnect(my_on_connect_handler)
    sleep(5) 
    connect(BROKER_IP, "", "")
    while not is_mqtt_ready:
        sleep(1)
        if not is_mqtt_ready: connect(BROKER_IP, "", "")

def main():
    init()
    connect_robustly()
    
    while True:
        # 1. READ SENSOR DATA (PPM)
        # Bypassing analog limitations via Slot 0 direct digital link
        ppm_level = customRead(0)
        if ppm_level is None: ppm_level = 0
        
        # 2. DATA BROADCAST
        publish(TOPIC, str(ppm_level), 0)
        setDeviceProperty(getName(), "value", ppm_level)
        
        # 3. SMART ACTUATOR LOGIC (CEILING FAN)
        # The Fan is connected to Slot 1. Mode 2 = High Speed, Mode 0 = OFF.
        if ppm_level > FAN_THRESHOLD_PPM:
            customWrite(1, 2) 
            print("CRITICAL: Air quality poor (" + str(ppm_level) + " PPM). Activating Ventilation.")
        else:
            customWrite(1, 0)
            print("STATUS: Air quality normal (" + str(ppm_level) + " PPM). Powering down Fan.")
            
        print("------------------")
        sleep(5)

if __name__ == "__main__":
    main()