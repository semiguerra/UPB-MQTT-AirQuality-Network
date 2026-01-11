from http import *
from mqttclient import *
from time import *

BROKER_IP = "192.168.10.10"

# --- GLOBAL STATE ---
# Stores the pre-calculated string: "AverageCO2|GateStatus"
current_campus_data = "0|0"
sensors = {"ac": 0, "regie": 0, "parking": 0, "gate": 0}

# --- DASHBOARD HTML ---
# Served directly from the SBC to avoid external file issues
HTML_CONTENT = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>UPB Smart Campus Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; background: #eef2f3; text-align: center; margin: 0; color: #333; }
        .nav { background: #004a99; color: white; padding: 20px; font-size: 22px; font-weight: bold; }
        .container { padding: 20px; }
        .card { background: white; width: 90%; max-width: 450px; margin: 12px auto; padding: 25px; border-radius: 20px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        .value { font-size: 32px; color: #004a99; font-weight: bold; margin: 10px 0; }
        .status-pill { padding: 6px 18px; border-radius: 25px; background: #95a5a6; color: white; font-size: 14px; font-weight: bold; }
        .network-info { background: #f8f9fa; border-top: 1px solid #eee; margin-top: 15px; padding-top: 10px; font-size: 13px; color: #666; }
        .footer { margin-top: 40px; font-size: 12px; color: #7f8c8d; padding-bottom: 20px; }
    </style>
</head>
<body>
    <div class="nav">UPB SMART CAMPUS</div>
    <div class="container">
        <div class="card">
            <h3>Campus Average Air Quality</h3>
            <div class="value"><span id="co2">--</span> <small>PPM</small></div>
            <p><span id="pill" class="status-pill">INITIALIZING...</span></p>
        </div>
        <div class="card">
            <h3>Smart Parking Access</h3>
            <p>Gate: <strong id="gate">CHECKING...</strong></p>
        </div>
        <div class="card">
            <h3>System Infrastructure</h3>
            <div class="network-info">
                <p><strong>Core:</strong> OSPF / Edge Gateway</p>
                <p><strong>Backbone:</strong> Fiber Optic</p>
                <p><strong>API:</strong> SBC Direct Polling</p>
            </div>
        </div>
    </div>
    <div class="footer">UPB Sensor Network 2026</div>
    <script>
        async function fetchData() {
            try {
                const r = await fetch('/data');
                if (!r.ok) throw new Error('Fetch failed');
                const d = await r.text();
                if (d.includes('|')) {
                    const p = d.split('|');
                    const co2 = parseInt(p[0]);
                    const gate = p[1] === '1';
                    document.getElementById('co2').innerText = co2;
                    const pill = document.getElementById('pill');
                    if (co2 < 200) {
                        pill.innerText = 'EXCELLENT QUALITY';
                        pill.style.background = '#2ecc71';
                    } else {
                        pill.innerText = 'POLLUTED AREA';
                        pill.style.background = '#e74c3c';
                    }
                    const g = document.getElementById('gate');
                    g.innerText = gate ? 'OPEN / GRANTED' : 'LOCKED / RESTRICTED';
                    g.style.color = gate ? '#2ecc71' : '#e74c3c';
                }
            } catch (e) {
                document.getElementById('co2').innerText = 'ERR';
            }
        }
        setInterval(fetchData, 2000);
        fetchData();
    </script>
</body>
</html>'''

# --- MQTT CALLBACK ---
def on_mqtt_message(status, description, packet):
    global sensors, current_campus_data
    topic = packet.get("topic")
    payload = packet.get("payload")
    
    # Process incoming telemetry
    if "upb/air/ac" in topic: sensors["ac"] = int(payload)
    elif "upb/air/regie" in topic: sensors["regie"] = int(payload)
    elif "upb/air/parking" in topic: sensors["parking"] = int(payload)
    elif "upb/parking/status" in topic: sensors["gate"] = 1 if payload == "OPEN" else 0
    
    # Update global string for HTTP responses
    avg = (sensors["ac"] + sensors["regie"] + sensors["parking"]) / 3
    current_campus_data = str(int(avg)) + "|" + str(sensors["gate"])
    print("[MQTT] Update: " + current_campus_data)

# --- HTTP ROUTE HANDLERS ---
def onRouteRoot(url, response):
    # Log request and send the full HTML dashboard
    print("[HTTP] Request for Dashboard from " + url)
    response.send(HTML_CONTENT)
	
def onRouteData(url, response):
    # Send only the raw telemetry string
    global current_campus_data
    response.send(current_campus_data)
    
# --- GLOBAL STATE ---
# Global flag to track the actual connection state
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
def main():
    # 1. Start MQTT
    init()
    onMessageReceived(on_mqtt_message)
    connect_robustly()
    sleep(2)
    subscribe("upb/#")
    
    # 2. Setup HTTP Routes
    HTTPServer.route("/", onRouteRoot)
    HTTPServer.route("/index.html", onRouteRoot)
    HTTPServer.route("/data", onRouteData)

    # 3. Start Server on Port 80
    # IMPORTANT: Ensure SBC -> Config -> Services -> HTTP is OFF
    print("SBC: HTTP Server starting... " + str(HTTPServer.start(80)))

    while True:
        sleep(5)

if __name__ == "__main__":
    main()