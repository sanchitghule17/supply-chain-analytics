# Aegis Logistics — Global Supply Chain Resilience Dashboard

An interactive, high-fidelity data analytics dashboard and predictive engine designed to analyze global shipping disruptions, audit carrier SLA compliance, and evaluate real-time shipment delay risks. 

This project is built using a modern Python data stack: **Streamlit** for the web interface, **SQLite** for relational database storage, **Plotly** for rich interactive visualizations, and **Scikit-Learn** for machine learning risk predictions.

---

## 🚀 Key Features

* **Executive KPI Panel**: Glowing, glassmorphic metric cards tracking critical operations metrics: On-Time Delivery Rate (OTDR), average transit delay hours, total count of SLA violations, and cumulative SLA financial penalty losses.
* **Interactive Congestion Map**: Dynamic Mapbox scatter plot showing global shipping port nodes, sized by shipment volume and colored by real-time port congestion indices.
* **Disruption Analytics**: Deep-dive charts highlighting carrier SLA compliance rates, average transit delays, and port dwell times correlation, alongside a live global event disruption log.
* **ML-Powered SLA Risk Predictor**: An interactive playground utilizing an in-memory **Random Forest Classifier** (trained on historical shipments) to compute real-time delay probability scores based on carrier, routes, weather forecast, and port congestion.

---

## 🛠️ Project Architecture & Data Pipeline

```mermaid
graph TD
    A[scripts/data_generator.py] -->|Simulates 6,000 Shipments| B[(data/raw/supply_chain.db)]
    B -->|ETL Engine & Feature Engineering| C[scripts/data_cleaning.py]
    C -->|Calculates Delay & Penalty Metrics| D[(Processed Tables in SQLite)]
    D -->|Relational Queries & KPIs| E[scripts/metrics_calc.py]
    D -->|Loads Data & Trains RF Classifier| F[app.py Streamlit App]
```

### 1. Data Ingestion & Database Simulation (`scripts/data_generator.py`)
Generates a highly realistic, relational SQLite database representing 2024–2025 global supply chain shipments, ports, and carrier contracts. The simulation models realistic disruption events including the Red Sea crisis, Panama Canal drought, severe weather, and port congestion.

### 2. ETL & Feature Engineering Pipeline (`scripts/data_cleaning.py`)
Acts as the data warehouse ETL tool. It:
* Cleans raw tables and standardizes schemas.
* Implements features: `is_delayed` (binary), `delay_duration_hours`, and route-based congestion metrics.
* Calculates SLA boundaries and financial penalties (capped at 50% of shipment value).

### 3. Business Intelligence Metrics (`scripts/metrics_calc.py`)
Executes analytical SQL queries to calculate business KPIs including carrier penalizations, high-risk lanes, and port dwell times.

### 4. Interactive Dashboard App (`app.py`)
A custom dark-themed web application that integrates the analytics views and feeds database shipments into the Random Forest prediction engine.

---

## 📂 Project Directory Structure

```text
supply-chain-analytics/
├── data/
│   └── raw/
│       └── supply_chain.db       # Relational SQLite database
├── scripts/
│   ├── data_generator.py         # DB simulation script
│   ├── data_cleaning.py          # ETL pipeline
│   └── metrics_calc.py           # SQL query analytics
├── app.py                        # Streamlit dashboard
├── requirements.txt              # Dependency packages
├── .gitignore                    # Version control exclusions
└── README.md                     # Documentation
```

---

## ⚙️ Installation & Local Setup

### Prerequisites
* Python 3.8 or higher
* Git

### Step-by-Step Run Guide

1. **Clone the repository:**
   ```bash
   git clone https://github.com/sanchitghule17/supply-chain-analytics.git
   cd supply-chain-analytics
   ```

2. **Set up a virtual environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On macOS/Linux
   # OR
   .venv\Scripts\activate     # On Windows
   ```

3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize and populate the database:**
   Run the data generator and ETL scripts to build your local database:
   ```bash
   python scripts/data_generator.py
   python scripts/data_cleaning.py
   ```

5. **Start the Streamlit Server:**
   ```bash
   streamlit run app.py
   ```

   Once started, the dashboard will open automatically in your browser at `http://localhost:8501`.

---

## 🔮 Machine Learning Risk Model

The predictive engine uses a **Random Forest Classifier** trained on the generated dataset. It maps the following features to estimate SLA violation risk:
* **Numeric**: `distance_km`, `shipment_value_usd`, `port_congestion_index`, `estimated_delivery_hours`
* **Categorical (One-Hot Encoded)**: `origin_port_id`, `destination_port_id`, `carrier_id`, `weather_condition`

The model yields an accuracy of **~89%**, outputting probability scores and actionable operational recommendations (such as route swapping or carrier upgrading) for high-risk transits.
