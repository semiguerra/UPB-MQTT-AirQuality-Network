from gpio import *
from time import *
from environment import *
from physical import *

# --- CONFIGURATION ---
ENVIRONMENT_TYPE = "CO2"
# 100% air concentration in PPM is 1,000,000
PPM_CONVERSION_FACTOR = 1000000 
# Threshold for the local LED (e.g., 1000 PPM)
ALARM_THRESHOLD_PPM = 1000

def setup():
    # Associate this device with CO2 environment variables
    setDeviceProperty(getName(), "environment", ENVIRONMENT_TYPE)
    print("CO2 SENSOR: Digital PPM Mode Online (customWrite)")

def detect():
    try:
        # 1. Read the environment type
        env_type = getDeviceProperty(getName(), "environment")
        
        # 2. Read the actual value from Packet Tracer simulation world
        # This returns a decimal percentage (e.g., 0.0004 for 0.04%)
        raw_percentage = Environment.get(env_type)
        
        if raw_percentage is None:
            raw_percentage = 0.0
            
        # 3. PPM Conversion Calculation: (percentage / 100) * 1,000,000
        # If raw_percentage is 0.04 (meaning 0.04%), result is 400 PPM
        ppm_value = int((raw_percentage / 100) * PPM_CONVERSION_FACTOR)
        
        print("Raw: " + str(raw_percentage) + " | Scaled: " + str(ppm_value) + " PPM")
        
        # 4. OUTPUTS
        # Update device property for external API access (SBC)
        setDeviceProperty(getName(), "value", ppm_value)
        
        # Send REAL PPM value via customWrite to the MCU (Slot 0)
        # This bypasses the 0-1023 analog limitation
        customWrite(1, ppm_value)
        
        # 5. Local visual feedback (Sensor's own LED)
        if ppm_value >= ALARM_THRESHOLD_PPM:
            digitalWrite(0, HIGH) # Alarm ON
        else:
            digitalWrite(0, LOW)  # Alarm OFF

    except Exception as e:
        print("Sensor Error: " + str(e))

def main():
    setup()
    while True:
        detect()
        delay(1000) # Check every second

if __name__ == "__main__":
    main()