import sqlite3
import pandas as pd
import numpy as np
import os

def clean_and_prepare_data():
    print("Starting ETL pipeline...")
    db_path = "data/raw/supply_chain.db"
    
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}. Please run data_generator.py first.")
        
    conn = sqlite3.connect(db_path)
    
    # Read tables into Pandas
    df_shipments = pd.read_sql_query("SELECT * FROM shipments", conn)
    df_carriers = pd.read_sql_query("SELECT * FROM carriers", conn)
    df_ports = pd.read_sql_query("SELECT * FROM ports", conn)
    df_disruptions = pd.read_sql_query("SELECT * FROM disruption_events", conn)
    
    print(f"Loaded {len(df_shipments)} shipments.")
    
    # 1. Clean Datetime fields
    df_shipments['order_date'] = pd.to_datetime(df_shipments['order_date'])
    
    # 2. Handle missing values (for robust pipeline demonstration)
    # Even though synthetic data has no missing values, it's vital for portfolio projects to demonstrate this.
    null_counts = df_shipments.isnull().sum()
    print("Null value counts before cleaning:")
    print(null_counts)
    
    df_shipments['weather_condition'] = df_shipments['weather_condition'].fillna('Unknown')
    df_shipments['port_congestion_index'] = df_shipments['port_congestion_index'].fillna(df_shipments['port_congestion_index'].median())
    
    # 3. Merge shipment and carrier details to perform business calculations
    df_merged = df_shipments.merge(df_carriers, on='carrier_id', how='left')
    
    # Calculate SLA delivery buffer
    # SLA threshold = estimated_delivery_hours + sla_delivery_hours_buffer
    df_merged['sla_threshold_hours'] = df_merged['estimated_delivery_hours'] + df_merged['sla_delivery_hours_buffer']
    
    # Calculate delay duration (hours)
    # Delay is defined as actual_delivery_hours - estimated_delivery_hours (if positive)
    # But for SLA penalty, it only triggers if actual exceeds sla_threshold_hours
    df_merged['delay_hours'] = (df_merged['actual_delivery_hours'] - df_merged['estimated_delivery_hours']).clip(lower=0)
    df_merged['sla_delay_hours'] = (df_merged['actual_delivery_hours'] - df_merged['sla_threshold_hours']).clip(lower=0)
    
    # Binary delay labels
    df_merged['is_delayed'] = (df_merged['actual_delivery_hours'] > df_merged['estimated_delivery_hours']).astype(int)
    df_merged['is_sla_violated'] = (df_merged['actual_delivery_hours'] > df_merged['sla_threshold_hours']).astype(int)
    
    # Calculate SLA penalty costs
    # SLA Penalty = sla_delay_hours * penalty_per_hour_usd
    # Cap penalties at 50% of the shipment value to reflect standard contract agreements
    raw_penalty = df_merged['sla_delay_hours'] * df_merged['penalty_per_hour_usd']
    max_allowed_penalty = df_merged['shipment_value_usd'] * 0.5
    df_merged['penalty_cost_usd'] = np.minimum(raw_penalty, max_allowed_penalty).round(2)
    
    # 4. Save processed data
    # We will split it back or save as a single rich analytics table
    # Let's save the cleaned shipments table with engineered features
    # Keeping only necessary columns for shipments
    shipments_processed = df_merged[[
        'shipment_id', 'order_date', 'origin_port_id', 'destination_port_id',
        'carrier_id', 'distance_km', 'shipment_value_usd', 'weather_condition',
        'port_congestion_index', 'estimated_delivery_hours', 'actual_delivery_hours',
        'delay_hours', 'sla_delay_hours', 'is_delayed', 'is_sla_violated', 'penalty_cost_usd'
    ]]
    
    shipments_processed.to_sql("processed_shipments", conn, if_exists="replace", index=False)
    
    # Save others
    df_carriers.to_sql("processed_carriers", conn, if_exists="replace", index=False)
    df_ports.to_sql("processed_ports", conn, if_exists="replace", index=False)
    df_disruptions.to_sql("processed_disruptions", conn, if_exists="replace", index=False)
    
    # 5. Output Diagnostics
    print("\nETL Pipeline Diagnostics:")
    print(f"Total Processed Shipments: {len(shipments_processed)}")
    print(f"Overall Delay Rate: {(shipments_processed['is_delayed'].mean() * 100):.2f}%")
    print(f"SLA Violation Rate: {(shipments_processed['is_sla_violated'].mean() * 100):.2f}%")
    total_penalty = shipments_processed['penalty_cost_usd'].sum()
    print(f"Total SLA Penalty Costs Calculated: ${total_penalty:,.2f}")
    
    conn.commit()
    conn.close()
    print("ETL pipeline completed and tables written successfully!")

if __name__ == "__main__":
    clean_and_prepare_data()
