import sqlite3
import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

def generate_data():
    print("Starting data generation...")
    # Ensure directories exist
    os.makedirs("data/raw", exist_ok=True)
    db_path = "data/raw/supply_chain.db"
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. Create Tables
    cursor.execute("DROP TABLE IF EXISTS shipments")
    cursor.execute("DROP TABLE IF EXISTS carriers")
    cursor.execute("DROP TABLE IF EXISTS ports")
    cursor.execute("DROP TABLE IF EXISTS disruption_events")
    
    cursor.execute("""
    CREATE TABLE carriers (
        carrier_id TEXT PRIMARY KEY,
        carrier_name TEXT,
        transport_mode TEXT,
        base_cost_per_km REAL,
        sla_delivery_hours_buffer INTEGER,
        penalty_per_hour_usd REAL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE ports (
        port_id TEXT PRIMARY KEY,
        port_name TEXT,
        country TEXT,
        latitude REAL,
        longitude REAL,
        avg_dwell_time_hours REAL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE disruption_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT,
        description TEXT,
        start_date TEXT,
        end_date TEXT,
        affected_region TEXT,
        severity_multiplier REAL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE shipments (
        shipment_id TEXT PRIMARY KEY,
        order_date TEXT,
        origin_port_id TEXT,
        destination_port_id TEXT,
        carrier_id TEXT,
        distance_km REAL,
        shipment_value_usd REAL,
        weather_condition TEXT,
        port_congestion_index REAL,
        estimated_delivery_hours REAL,
        actual_delivery_hours REAL,
        FOREIGN KEY(origin_port_id) REFERENCES ports(port_id),
        FOREIGN KEY(destination_port_id) REFERENCES ports(port_id),
        FOREIGN KEY(carrier_id) REFERENCES carriers(carrier_id)
    )
    """)
    
    # 2. Populate Carriers
    carriers_data = [
        ("FASTSHIP", "FastShip Logistics", "Air", 1.20, 12, 150.00),
        ("OCEANIC", "Oceanic Maritime", "Sea", 0.15, 72, 50.00),
        ("LOGIFLEX", "LogiFlex Freight", "Land", 0.45, 24, 75.00),
        ("GLOBEX", "Globex Global", "Air", 1.45, 8, 200.00),
        ("ATLANTIC", "Atlantic Shipping", "Sea", 0.12, 96, 40.00)
    ]
    cursor.executemany("INSERT INTO carriers VALUES (?, ?, ?, ?, ?, ?)", carriers_data)
    
    # 3. Populate Ports
    ports_data = [
        ("USLAX", "Port of Los Angeles", "USA", 33.74, -118.26, 36.5),
        ("NLRTM", "Port of Rotterdam", "Netherlands", 51.92, 4.48, 24.0),
        ("SGSIN", "Port of Singapore", "Singapore", 1.27, 103.80, 18.0),
        ("CNSHA", "Port of Shanghai", "China", 31.23, 121.47, 28.5),
        ("DEHAM", "Port of Hamburg", "Germany", 53.55, 9.99, 30.0),
        ("JPTYO", "Port of Tokyo", "Japan", 35.68, 139.76, 20.0),
        ("INBOM", "Jawaharlal Nehru Port (Mumbai)", "India", 18.95, 72.95, 34.0),
        ("AUSYD", "Port of Sydney", "Australia", -33.85, 151.21, 22.0)
    ]
    cursor.executemany("INSERT INTO ports VALUES (?, ?, ?, ?, ?, ?)", ports_data)
    
    # 4. Populate Disruption Events (2024-2025)
    disruptions = [
        ("Geopolitical", "Red Sea Transit Disruption", "2024-01-10", "2024-06-30", "SGSIN-NLRTM", 1.6),
        ("Weather", "Panama Canal Drought Restrictions", "2024-03-15", "2024-09-01", "CNSHA-USLAX", 1.4),
        ("Port Strike", "Hamburg Port Workers Strike", "2024-07-02", "2024-07-15", "NLRTM-DEHAM", 1.8),
        ("Weather", "Typhoon Gaemi in East China Sea", "2024-07-20", "2024-07-28", "CNSHA-JPTYO", 1.5),
        ("Weather", "Severe Winter Storms in Atlantic", "2024-12-15", "2025-01-15", "USLAX-NLRTM", 1.3),
        ("Port Strike", "US East Coast Port Strike", "2024-10-01", "2024-10-10", "NLRTM-USLAX", 1.7),
        ("Geopolitical", "Suez Canal Congestion Spillover", "2025-03-01", "2025-05-15", "CNSHA-NLRTM", 1.5)
    ]
    cursor.executemany("INSERT INTO disruption_events (event_type, description, start_date, end_date, affected_region, severity_multiplier) VALUES (?, ?, ?, ?, ?, ?)", disruptions)
    
    # 5. Populate Shipments
    np.random.seed(42)
    random.seed(42)
    
    num_shipments = 6000
    start_date = datetime(2024, 1, 1)
    
    shipments_list = []
    
    # Helper to calculate distance (approximate simplified logic for simulation)
    # Using simple Euclidean distance scaled to km
    def get_distance(p1, p2):
        lat1, lon1 = p1[3], p1[4]
        lat2, lon2 = p2[3], p2[4]
        # Rough distance calculation
        d = np.sqrt((lat1-lat2)**2 + (lon1-lon2)**2) * 111
        if d < 500:
            d = 500 # minimum distance
        return round(d, 2)
    
    ports_dict = {p[0]: p for p in ports_data}
    carriers_dict = {c[0]: c for c in carriers_data}
    
    weather_options = ["Clear", "Rain", "Storm", "Fog"]
    weather_probs = [0.70, 0.18, 0.07, 0.05]
    
    for i in range(num_shipments):
        shipment_id = f"SH-{20240000 + i}"
        
        # Pick random distinct ports
        orig_id, dest_id = random.sample(list(ports_dict.keys()), 2)
        orig = ports_dict[orig_id]
        dest = ports_dict[dest_id]
        
        # Calculate distance
        distance = get_distance(orig, dest)
        
        # Filter carriers by transport mode
        # Sea for long distance, Air/Land for others, etc.
        # For simplicity, filter based on port coordinates (sea for different landmasses, air for express, land for close)
        is_sea_lane = ("USA" in [orig[2], dest[2]] and "Netherlands" in [orig[2], dest[2]]) or \
                      ("China" in [orig[2], dest[2]] and "USA" in [orig[2], dest[2]]) or \
                      ("Singapore" in [orig[2], dest[2]] and "Netherlands" in [orig[2], dest[2]])
        
        if is_sea_lane:
            available_carriers = [c for c in carriers_data if c[2] == "Sea"]
        else:
            # Let's say all carriers are available, but weighted
            available_carriers = carriers_data
            
        carrier = random.choice(available_carriers)
        carrier_id = carrier[0]
        
        # Order date spaced over 2024 and 2025
        days_offset = random.randint(0, 720)
        ord_date = start_date + timedelta(days=days_offset)
        ord_date_str = ord_date.strftime("%Y-%m-%d %H:%M:%S")
        
        # Shipment value
        shipment_value = round(float(np.random.exponential(scale=50000) + 5000), 2)
        
        # Base estimated hours (depends on distance and speed of mode)
        speed = 800 if carrier[2] == "Air" else (25 if carrier[2] == "Sea" else 80) # km/h
        base_hours = distance / speed
        
        # Add port dwell time estimation
        port_dwell = orig[5] + dest[5]
        est_hours = round(base_hours + port_dwell, 1)
        
        # Generate weather conditions
        weather = np.random.choice(weather_options, p=weather_probs)
        
        # Generate congestion level
        congestion = round(float(np.random.beta(a=2, b=5)), 3) # skewed towards lower congestion
        
        # Calculate delay multipliers
        multiplier = 1.0
        
        # 1. Weather impact
        if weather == "Storm":
            multiplier += 0.25
        elif weather == "Fog":
            multiplier += 0.10
        elif weather == "Rain":
            multiplier += 0.05
            
        # 2. Congestion impact
        multiplier += congestion * 0.4
        
        # 3. Disruption events check
        for dis in disruptions:
            dis_start = datetime.strptime(dis[2], "%Y-%m-%d")
            dis_end = datetime.strptime(dis[3], "%Y-%m-%d")
            
            # If order fell within disruption period
            if dis_start <= ord_date <= dis_end:
                # Check if it was on the affected lane
                affected_ports = dis[4].split("-")
                if (orig_id == affected_ports[0] and dest_id == affected_ports[1]) or \
                   (orig_id == affected_ports[1] and dest_id == affected_ports[0]):
                    multiplier += (dis[5] - 1.0)
                    
        # Calculate actual delivery hours with some random noise
        noise = np.random.normal(loc=1.0, scale=0.08)
        actual_hours = round(est_hours * multiplier * max(0.8, noise), 1)
        
        shipments_list.append((
            shipment_id, ord_date_str, orig_id, dest_id, carrier_id,
            distance, shipment_value, weather, congestion, est_hours, actual_hours
        ))
        
    cursor.executemany("""
    INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, shipments_list)
    
    conn.commit()
    conn.close()
    print(f"Data generation complete! Saved {num_shipments} shipments to {db_path}.")

if __name__ == "__main__":
    generate_data()
