import sqlite3
import pandas as pd
import os

def run_kpi_queries():
    print("Running SQL KPI Queries...")
    db_path = "data/raw/supply_chain.db"
    
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}. Please run ETL pipeline first.")
        
    conn = sqlite3.connect(db_path)
    
    # 1. Carrier Performance Metrics
    carrier_kpi_query = """
    SELECT 
        c.carrier_id,
        c.carrier_name,
        c.transport_mode,
        COUNT(s.shipment_id) AS total_shipments,
        ROUND(SUM(CASE WHEN s.is_delayed = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(s.shipment_id), 2) AS otdr_percent,
        ROUND(AVG(s.delay_hours), 2) AS avg_delay_hours,
        SUM(s.is_sla_violated) AS sla_violations,
        ROUND(SUM(s.penalty_cost_usd), 2) AS total_penalties_usd
    FROM processed_carriers c
    LEFT JOIN processed_shipments s ON c.carrier_id = s.carrier_id
    GROUP BY c.carrier_id
    ORDER BY otdr_percent DESC
    """
    df_carrier_kpis = pd.read_sql_query(carrier_kpi_query, conn)
    print("\n--- Carrier KPI Summary ---")
    print(df_carrier_kpis)
    
    # 2. Port Congestion and Performance
    port_kpi_query = """
    SELECT 
        p.port_id,
        p.port_name,
        p.country,
        p.avg_dwell_time_hours AS base_dwell_time,
        ROUND(AVG(s.port_congestion_index) * 100, 2) AS avg_congestion_percent,
        COUNT(s.shipment_id) AS shipments_handled
    FROM processed_ports p
    LEFT JOIN processed_shipments s ON p.port_id = s.origin_port_id OR p.port_id = s.destination_port_id
    GROUP BY p.port_id
    ORDER BY shipments_handled DESC
    """
    df_port_kpis = pd.read_sql_query(port_kpi_query, conn)
    print("\n--- Port KPI Summary ---")
    print(df_port_kpis)
    
    # 3. High Risk Lanes (Top 5 Routes by Average Delay)
    lane_kpi_query = """
    SELECT 
        s.origin_port_id,
        po.port_name AS origin_port_name,
        s.destination_port_id,
        pd.port_name AS destination_port_name,
        COUNT(s.shipment_id) AS shipment_count,
        ROUND(AVG(s.delay_hours), 2) AS avg_delay_hours,
        ROUND(SUM(s.penalty_cost_usd), 2) AS total_penalties_usd
    FROM processed_shipments s
    JOIN processed_ports po ON s.origin_port_id = po.port_id
    JOIN processed_ports pd ON s.destination_port_id = pd.port_id
    GROUP BY s.origin_port_id, s.destination_port_id
    ORDER BY avg_delay_hours DESC
    LIMIT 5
    """
    df_lane_kpis = pd.read_sql_query(lane_kpi_query, conn)
    print("\n--- Top 5 Vulnerable Shipping Lanes ---")
    print(df_lane_kpis)
    
    conn.close()
    return df_carrier_kpis, df_port_kpis, df_lane_kpis

if __name__ == "__main__":
    run_kpi_queries()
