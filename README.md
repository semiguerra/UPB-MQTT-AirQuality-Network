# MQTT-Based Distributed Sensor Network for Air Quality
### UPB Smart Campus Project

This project implements a **Distributed Sensor Network (DSN)** for real-time CO2 monitoring using Cisco Packet Tracer, MQTT, and OSPF.

## Key Features
- **Network Architecture**: Cisco Three-Tier Hierarchical Model.
- **Routing**: OSPF dynamic routing with sub-3s failover resilience.
- **IoT Stack**: MQTT messaging protocol for telemetry exchange.
- **Edge Intelligence**: Real-time PPM conversion and coordinate-based sensing.

## Repository Structure
- `/scripts`: Python source code for MCUs and the SBC Gateway.
- `/docs`: Technical documentation and network analysis.
- `*.pkt`: Cisco Packet Tracer simulation file.

## How to run
1. Open the `.pkt` file in Cisco Packet Tracer (v8.2 or higher).
2. Wait for OSPF convergence (green lights on all routers).
3. Open the SBC terminal to verify the HTTP Server is running.
4. Access the dashboard via `http://upb.campus` on any laptop browser. You can also interact in the "Physical" Layout with the UPB Campus Network