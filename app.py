import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
import os
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# Page Configuration
st.set_page_config(
    page_title="Aegis Logistics - Supply Chain Resilience Dashboard",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium CSS Injection
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');
    
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Outfit', sans-serif;
        background-color: #0b0e14;
        color: #e2e8f0;
    }
    
    /* Header styling */
    .main-title {
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        font-size: 36px;
        margin-bottom: 5px;
    }
    
    .subtitle {
        color: #8a99ad;
        font-size: 16px;
        margin-bottom: 25px;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0f131a !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Card Container */
    .glass-card {
        background: rgba(17, 25, 40, 0.75);
        backdrop-filter: blur(16px) saturate(180%);
        border: 1px solid rgba(255, 255, 255, 0.075);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# Database Connection Helper
@st.cache_data
def get_db_data():
    db_path = "data/raw/supply_chain.db"
    if not os.path.exists(db_path):
        return None
    conn = sqlite3.connect(db_path)
    shipments = pd.read_sql_query("SELECT * FROM processed_shipments", conn)
    carriers = pd.read_sql_query("SELECT * FROM processed_carriers", conn)
    ports = pd.read_sql_query("SELECT * FROM processed_ports", conn)
    disruptions = pd.read_sql_query("SELECT * FROM processed_disruptions", conn)
    conn.close()
    
    # Parse dates
    shipments['order_date'] = pd.to_datetime(shipments['order_date'])
    return shipments, carriers, ports, disruptions

# Cache ML Model Training
@st.cache_resource
def train_prediction_model(df_shipments):
    # Prepare features for ML
    df = df_shipments.copy()
    
    # Select feature columns
    cat_cols = ['origin_port_id', 'destination_port_id', 'carrier_id', 'weather_condition']
    num_cols = ['distance_km', 'shipment_value_usd', 'port_congestion_index', 'estimated_delivery_hours']
    
    X_cat = pd.get_dummies(df[cat_cols], drop_first=False)
    X_num = df[num_cols]
    
    X = pd.concat([X_num, X_cat], axis=1)
    y = df['is_sla_violated']
    
    # Train test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train Random Forest
    clf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    clf.fit(X_train, y_train)
    
    accuracy = clf.score(X_test, y_test)
    
    # Save the columns structure to align user inputs
    model_columns = X.columns.tolist()
    
    return clf, model_columns, accuracy, cat_cols, num_cols

# Load data
data = get_db_data()

if data is None:
    st.error("No processed data found. Please run the ETL pipeline first using the sidebar or scripts.")
    if st.button("Run ETL Pipeline Now"):
        with st.spinner("Generating and processing data..."):
            os.system(".venv\\Scripts\\python.exe scripts/data_generator.py")
            os.system(".venv\\Scripts\\python.exe scripts/data_cleaning.py")
            st.rerun()
else:
    shipments, carriers, ports, disruptions = data
    
    # Train ML Model in background
    clf, model_columns, accuracy, cat_cols, num_cols = train_prediction_model(shipments)

    # Sidebar
    st.sidebar.image("https://img.icons8.com/nolan/128/delivery-concentric-circles.png", width=70)
    st.sidebar.markdown("<h2 style='color: #4facfe; margin-top: 0;'>Aegis Sentinel</h2>", unsafe_allow_html=True)
    st.sidebar.write("Global Supply Chain Control Room")
    st.sidebar.markdown("---")
    
    # Filters
    st.sidebar.subheader("Global Filters")
    all_carriers = ["All"] + list(carriers['carrier_id'].unique())
    selected_carrier = st.sidebar.selectbox("Select Carrier", all_carriers)
    
    all_origins = ["All"] + list(ports['port_id'].unique())
    selected_origin = st.sidebar.selectbox("Origin Port", all_origins)
    
    # Filter shipments data
    filtered_shipments = shipments.copy()
    if selected_carrier != "All":
        filtered_shipments = filtered_shipments[filtered_shipments['carrier_id'] == selected_carrier]
    if selected_origin != "All":
        filtered_shipments = filtered_shipments[filtered_shipments['origin_port_id'] == selected_origin]
        
    st.sidebar.markdown("---")
    st.sidebar.write(f"Showing **{len(filtered_shipments):,}** of **{len(shipments):,}** shipments.")
    st.sidebar.caption(f"ML Model Accuracy: **{accuracy * 100:.1f}%**")

    # Main Page Header
    st.markdown("<h1 class='main-title'>Global Supply Chain Resilience</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Real-time delay tracking, carrier performance audit, and predictive SLA risk intelligence</p>", unsafe_allow_html=True)

    # Glassmorphic KPI Cards
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    
    # Calculate KPIs
    total_orders = len(filtered_shipments)
    otdr = (filtered_shipments['is_delayed'] == 0).mean() * 100
    sla_violations = filtered_shipments['is_sla_violated'].sum()
    total_penalties = filtered_shipments['penalty_cost_usd'].sum()
    avg_delay = filtered_shipments['delay_hours'].mean()
    
    # Generate HTML Cards
    def render_card(title, val, desc, color):
        st.markdown(f"""
        <div style="
            background: rgba(17, 25, 40, 0.75);
            backdrop-filter: blur(16px) saturate(180%);
            border: 1px solid rgba(255, 255, 255, 0.075);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            border-left: 5px solid {color};
            margin-bottom: 20px;
        ">
            <h5 style="color: #8a99ad; margin: 0; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 1px;">{title}</h5>
            <h2 style="color: #ffffff; margin: 10px 0 5px 0; font-size: 26px; font-weight: 700;">{val}</h2>
            <p style="color: #a0aec0; margin: 0; font-size: 11px;">{desc}</p>
        </div>
        """, unsafe_allow_html=True)

    with kpi_col1:
        render_card("On-Time Delivery Rate", f"{otdr:.1f}%", f"{total_orders - filtered_shipments['is_delayed'].sum():,} of {total_orders:,} shipments on time", "#00f2fe")
    with kpi_col2:
        render_card("Average Delay", f"{avg_delay:.1f} Hrs", "Mean transit delay hours over scheduled ETD", "#facc15")
    with kpi_col3:
        render_card("SLA Violations", f"{sla_violations:,}", f"{(sla_violations/total_orders*100):.1f}% of shipments violated SLA buffer", "#f56565")
    with kpi_col4:
        render_card("SLA Financial Penalty", f"${total_penalties:,.2f}", f"Cumulative penalty losses incurred from late fees", "#ed64a6")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["🗺️ Global Flows & Map", "📊 Disruption Analytics", "🔮 SLA Risk Predictor"])

    # Tab 1: Map and flows
    with tab1:
        st.markdown("### Port Status & Congestion Map")
        st.write("Visualizing port nodes: Size represents shipments handled; Color indicates average congestion index.")
        
        # Merge port metrics
        port_stats = shipments.groupby('origin_port_id').agg(
            shipment_count=('shipment_id', 'count'),
            avg_congestion=('port_congestion_index', 'mean')
        ).reset_index()
        
        port_stats = port_stats.merge(ports, left_on='origin_port_id', right_on='port_id')
        
        # Create map
        fig_map = px.scatter_mapbox(
            port_stats,
            lat="latitude",
            lon="longitude",
            size="shipment_count",
            color="avg_congestion",
            color_continuous_scale=px.colors.sequential.Sunsetdark,
            hover_name="port_name",
            hover_data={"country": True, "shipment_count": True, "avg_congestion": ":.2f"},
            zoom=1,
            height=500
        )
        
        fig_map.update_layout(
            mapbox_style="carto-darkmatter",
            margin={"r":0,"t":0,"l":0,"b":0},
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#e2e8f0'
        )
        
        st.plotly_chart(fig_map, use_container_width=True)
        
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            st.markdown("### Top Active Vulnerable Shipping Lanes")
            # Calculate lane KPIs using SQL equivalent
            lane_stats = filtered_shipments.groupby(['origin_port_id', 'destination_port_id']).agg(
                shipment_count=('shipment_id', 'count'),
                avg_delay=('delay_hours', 'mean'),
                total_penalty=('penalty_cost_usd', 'sum')
            ).reset_index().sort_values(by='avg_delay', ascending=False).head(5)
            
            # Map names
            ports_mapping = dict(zip(ports['port_id'], ports['port_name']))
            lane_stats['Origin'] = lane_stats['origin_port_id'].map(ports_mapping)
            lane_stats['Destination'] = lane_stats['destination_port_id'].map(ports_mapping)
            
            fig_lanes = px.bar(
                lane_stats,
                x='avg_delay',
                y=lane_stats['Origin'] + " ➔ " + lane_stats['Destination'],
                orientation='h',
                title="Top 5 Lanes by Avg Delay (Hours)",
                color='avg_delay',
                color_continuous_scale=px.colors.sequential.Viridis,
                labels={'x': 'Average Delay (Hours)', 'y': 'Lane'}
            )
            fig_lanes.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#e2e8f0',
                height=300
            )
            st.plotly_chart(fig_lanes, use_container_width=True)
            
        with col_m2:
            st.markdown("### Daily Delivery Trends")
            filtered_shipments['order_date_day'] = filtered_shipments['order_date'].dt.to_period('W').dt.to_timestamp()
            trend_df = filtered_shipments.groupby('order_date_day').agg(
                otdr=('is_delayed', lambda x: (x == 0).mean() * 100),
                avg_congestion=('port_congestion_index', 'mean')
            ).reset_index()
            
            fig_trend = go.Figure()
            fig_trend.add_trace(go.Scatter(
                x=trend_df['order_date_day'], y=trend_df['otdr'],
                name="On-Time Rate %", line=dict(color='#00f2fe', width=3)
            ))
            fig_trend.update_layout(
                title="Weekly On-Time Delivery Rate (%) Trend",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#e2e8f0',
                height=300,
                xaxis_title="Timeline",
                yaxis_title="OTDR %"
            )
            st.plotly_chart(fig_trend, use_container_width=True)

    # Tab 2: Disruption analysis
    with tab2:
        col_d1, col_d2 = st.columns(2)
        
        with col_d1:
            st.markdown("### Carrier Performance Audit")
            carrier_stats = filtered_shipments.groupby('carrier_id').agg(
                otdr=('is_delayed', lambda x: (x == 0).mean() * 100),
                avg_delay=('delay_hours', 'mean'),
                penalties=('penalty_cost_usd', 'sum')
            ).reset_index()
            
            fig_carrier = px.bar(
                carrier_stats,
                x='carrier_id',
                y='otdr',
                color='avg_delay',
                title="On-Time Delivery Rate (OTDR %) vs. Avg Delay by Carrier",
                labels={'otdr': 'On-Time Rate %', 'avg_delay': 'Avg Delay (Hrs)'},
                color_continuous_scale=px.colors.sequential.Oranges
            )
            fig_carrier.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#e2e8f0',
                height=350
            )
            st.plotly_chart(fig_carrier, use_container_width=True)
            
        with col_d2:
            st.markdown("### Port Dwell Time & Congestion Correlation")
            fig_scatter = px.scatter(
                filtered_shipments.sample(n=min(len(filtered_shipments), 1000)),
                x='port_congestion_index',
                y='delay_hours',
                color='weather_condition',
                size='shipment_value_usd',
                hover_data=['carrier_id'],
                title="Congestion Index vs. Delay Hours (Sampled 1000 Shipments)",
                labels={'port_congestion_index': 'Port Congestion Index', 'delay_hours': 'Delay (Hours)'},
                color_discrete_sequence=px.colors.qualitative.Safe
            )
            fig_scatter.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#e2e8f0',
                height=350
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
            
        # Disruption event log
        st.markdown("### Logged Global Disruption Events (2024-2025)")
        st.dataframe(
            disruptions,
            column_config={
                "event_type": "Disruption Type",
                "description": "Event Description",
                "start_date": "Start Date",
                "end_date": "End Date",
                "affected_region": "Affected Lane",
                "severity_multiplier": "Severity Multiplier"
            },
            hide_index=True,
            use_container_width=True
        )

    # Tab 3: SLA Risk Predictor
    with tab3:
        st.markdown("### 🔮 SLA Risk Predictor Playground")
        st.write("Input the parameters of a proposed shipment below to evaluate the probability of violating the SLA buffer (Estimated Delivery Hours + SLA Hours Buffer).")
        
        # Grid input
        pred_col1, pred_col2, pred_col3 = st.columns(3)
        
        with pred_col1:
            in_origin = st.selectbox("Origin Port", ports['port_id'].unique(), index=0)
            in_dest = st.selectbox("Destination Port", ports['port_id'].unique(), index=1)
            in_carrier = st.selectbox("Carrier", carriers['carrier_id'].unique(), index=0)
            
        with pred_col2:
            # Get default distance between ports
            orig_row = ports[ports['port_id'] == in_origin].iloc[0]
            dest_row = ports[ports['port_id'] == in_dest].iloc[0]
            d = np.sqrt((orig_row['latitude']-dest_row['latitude'])**2 + (orig_row['longitude']-dest_row['longitude'])**2) * 111
            default_distance = float(max(500.0, round(d, 2)))
            
            in_distance = st.number_input("Distance (km)", min_value=100.0, max_value=25000.0, value=default_distance)
            in_value = st.number_input("Shipment Value ($)", min_value=1000.0, max_value=1000000.0, value=50000.0)
            
        with pred_col3:
            in_weather = st.selectbox("Current Weather Forecast", ["Clear", "Rain", "Fog", "Storm"])
            in_congestion = st.slider("Port Congestion Index", min_value=0.0, max_value=1.0, value=0.15, step=0.01)
            
            # Calculate default estimated hours
            carrier_row = carriers[carriers['carrier_id'] == in_carrier].iloc[0]
            speed = 800 if carrier_row['transport_mode'] == "Air" else (25 if carrier_row['transport_mode'] == "Sea" else 80)
            base_hours = in_distance / speed
            port_dwell = orig_row['avg_dwell_time_hours'] + dest_row['avg_dwell_time_hours']
            default_est = float(round(base_hours + port_dwell, 1))
            
            in_est_hours = st.number_input("Estimated Delivery Hours (Scheduled)", min_value=1.0, max_value=1000.0, value=default_est)

        if st.button("Evaluate SLA Violation Risk", type="primary"):
            # Create a dictionary matching the model columns structure
            input_dict = {col: 0 for col in model_columns}
            
            # Populate numeric fields
            input_dict['distance_km'] = in_distance
            input_dict['shipment_value_usd'] = in_value
            input_dict['port_congestion_index'] = in_congestion
            input_dict['estimated_delivery_hours'] = in_est_hours
            
            # Populate categorical fields (one-hot encoded keys)
            if f'origin_port_id_{in_origin}' in input_dict:
                input_dict[f'origin_port_id_{in_origin}'] = 1
            if f'destination_port_id_{in_dest}' in input_dict:
                input_dict[f'destination_port_id_{in_dest}'] = 1
            if f'carrier_id_{in_carrier}' in input_dict:
                input_dict[f'carrier_id_{in_carrier}'] = 1
            if f'weather_condition_{in_weather}' in input_dict:
                input_dict[f'weather_condition_{in_weather}'] = 1
                
            # Convert to DataFrame
            input_df = pd.DataFrame([input_dict])
            
            # Reorder columns to match model
            input_df = input_df[model_columns]
            
            # Run prediction
            prob = clf.predict_proba(input_df)[0][1] # Probability of SLA violation
            
            # Display result
            st.markdown("---")
            res_col1, res_col2 = st.columns([1, 2])
            
            with res_col1:
                st.markdown("### Risk Analysis Report")
                if prob < 0.3:
                    st.success("🟢 LOW RISK")
                    risk_color = "#48bb78"
                elif prob < 0.7:
                    st.warning("🟡 MODERATE RISK")
                    risk_color = "#ecc94b"
                else:
                    st.error("🔴 HIGH RISK")
                    risk_color = "#f56565"
                    
                st.metric("SLA Violation Probability", f"{prob * 100:.1f}%")
                
            with res_col2:
                # Gauge representation using Plotly
                fig_gauge = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = prob * 100,
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    title = {'text': "Delay Risk Level", 'font': {'size': 20, 'color': '#ffffff'}},
                    number = {'suffix': "%", 'font': {'color': '#ffffff'}},
                    gauge = {
                        'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#ffffff"},
                        'bar': {'color': risk_color},
                        'bgcolor': "rgba(0,0,0,0)",
                        'borderwidth': 2,
                        'bordercolor': "rgba(255, 255, 255, 0.1)",
                        'steps': [
                            {'range': [0, 30], 'color': 'rgba(72, 187, 120, 0.15)'},
                            {'range': [30, 70], 'color': 'rgba(236, 201, 75, 0.15)'},
                            {'range': [70, 100], 'color': 'rgba(245, 101, 101, 0.15)'}
                        ]
                    }
                ))
                fig_gauge.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)',
                    font={'color': "#ffffff", 'family': "Outfit"},
                    height=250,
                    margin=dict(t=30, b=0, l=30, r=30)
                )
                st.plotly_chart(fig_gauge, use_container_width=True)
                
            # Actionable advice
            st.markdown("#### Operational Recommendations:")
            if prob < 0.3:
                st.write("✓ The shipment is predicted to arrive well within the SLA window. Proceed with current routing and carrier.")
            elif prob < 0.7:
                st.write("⚠ **Caution**: Port congestion or current weather shows potential signs of delay. Consider monitoring the port dwell times closely or notifying the client of a potential minor delay.")
            else:
                st.write("🗙 **Alert**: Extremely high risk of SLA penalty. It is recommended to:")
                st.write("1. **Re-route**: Choose a destination or origin port combination with lower congestion index.")
                st.write("2. **Switch Carrier**: Upgrade to an Air Express carrier (e.g. GLOBEX) if cost permits, to bypass shipping lane delays.")
                st.write("3. **Reschedule**: Delay order dispatch until weather forecast changes to Clear.")
