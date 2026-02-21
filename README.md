# AIRnext - Street-Level Air Intelligence for Chennai

## vision
Build a real-time, street-level air quality forecasting platform for Chennai. High impact, high fidelity, zero fluff. AIRnext leverages traffic congestion patterns to predict air quality spikes before they happen.

## Current Status: 🚀 Phase 4: Multi-Station Ingestion Active
The project is currently streaming live air quality and traffic data across 7 key stations in Chennai, with AI interference running in real-time.

## Completed Milestones (B.L.A.S.T Framework)

### [B] Backbone: Database Provisioning
- **Supabase Core**: Postgres database live on Google Cloud.
- **PostGIS Extension**: Enabled for spatial-temporal data management.
- **Schemas**: `sensor_data` (live polling) and `route_logs` (exposure analytics) tables initialized with GIST spatial indexing.

### [L] Logic: Multi-Station Ingestion
- **Polling Pipeline**: `ingestion_service.py` is a high-performance asynchronous poller using `httpx`.
- **Spatial Bounds**: Upgraded to a 12.8, 80.0 -> 13.2, 80.4 bounding box to cover the entire Chennai corridor.
- **API Matrix**: Real-time data synthesis from WAQI (AQI), TomTom (Traffic Flow), and Tomorrow.io (Weather).

### [A] AI Brain: XGBoost Prediction
- **Model Architecture**: XGBoost Regressor trained on a thousand-row synthetic correlation matrix.
- **Core Signal**: Targeted $PM_{2.5}$ forecasting based on Rush Hour windows (08:00-10:00, 17:00-20:00) and exponential congestion penalties.
- **Live Inference**: Every data poll automatically triggers an inference pass, writing projected AQI values to the database.

---

## 🛠️ Setup Guide

To get AIRnext running on your local machine:

1. **Install Dependencies**:
   ```bash
   pip install httpx supabase python-dotenv xgboost scikit-learn numpy pandas matplotlib
   ```

2. **Environment Setup**:
   - Copy `.env.example` to `.env`.
   - Fill in your API keys for Supabase, WAQI, TomTom, and Tomorrow.io.

3. **Database Setup**:
   - Execute the SQL found in `spec.md` (or the SQL snippet in the database provisioning section) within your Supabase SQL Editor.
   - (Optional) Add the `get_nearest_sensor_data` RPC function for optimized routing.

4. **Run the Engine**:
   - **Ingestion**: `python ingestion_service.py` (Starts the 15-minute polling loop).
   - **Routing**: Use `routing_engine.py` to calculate exposure-optimized routes.

---

## 🧠 Core Logic: The Golden Proxy Formula

AIRnext doesn't just trust sparse government sensors; it computes **Hyper-Local Exposure** using real-time traffic flow. 

For every road segment, we calculate a `congestion_index` (Current Speed / Free Flow Speed):

- **Gridlock Penalty**: If the index falls below **0.4**, we apply an exponential penalty where $AQI_{new} = AQI_{base} \times (1 / index)$. 
  - *Example: A car in gridlock (index 0.2) exposes passengers to 5x the base station reading.*
- **Cleanliness Bonus**: If the index is above **0.8**, we grant a **10% Bonus** ($0.9x$) reflecting better air dispersion on free-flowing roads.
- **Neutral**: Between 0.4 and 0.8, the base station reading is used.

This ensures that the "Cleanest Route" is scientifically backed by engine-idling and dispersion physics.

## Project Architecture
```text
AIRnext/
├── .env                    # Secure API Key Management
├── .env.example            # Environment Template for Teammates
├── .gitignore              # Dependency & Secret exclusion
├── aqi_model.json           # Serialized XGBoost AI "Brain"
├── check_importance.py     # Model diagnostics & feature weight analysis
├── ingestion_service.py    # Main asynchronous data pipeline
├── routing_engine.py       # Production Routing & Exposure Scoring
├── spec.md                 # Single Source of Truth / Project PRD
├── train_model.py          # Synthetic data generator & model trainer
└── README.md               # Project Ledger (You are here)
```

## File Manifest
- **`spec.md`**: The technical blue-print and "Single Source of Truth." If it's not in the spec, it's not in the app.
- **`ingestion_service.py`**: The "Heart" of the system. Handles multi-station polling, weather fetching, and live AI inference.
- **`train_model.py`**: The "Forge." Generates a high-quality synthetic dataset to establish the traffic-pollution relationship and trains the model.
- **`aqi_model.json`**: The "Brain." A weight-optimized XGBoost regressor that translates raw traffic speed into health insights.
- **`.env`**: The "Safe." Manages credentials for Supabase, WAQI, TomTom, and Tomorrow.io.
- **`check_importance.py`**: The "Diagnostic." Generates gain/weight plots to ensure the AI's logic aligns with urban pollution reality.

## Technical Stack
- **Database**: Supabase (Postgres + PostGIS)
- **API (Traffic)**: TomTom Flow API
- **API (Pollution)**: WAQI (aqicn.org)
- **API (Weather)**: Tomorrow.io (1km grid)
- **AI**: XGBoost (XGBRegressor)
- **Backend**: Python (FastAPI / Asynchronous logic)

---

## The 'Station Bias' Challenge
Urban air quality sensors are typically sparsely placed at high-altitude government buildings, which often underestimate the actual pollution levels faced by commuters at street level. 

**AIRnext** solves this through **Traffic Multipliers**. By using real-time TomTom congestion indices as a primary feature, we apply an exponential pollution penalty as traffic speed drops. This allows us to transform "Sparse Station Data" into "Dense Street-Level Intelligence," providing users with a high-fidelity prediction of the air they are actually breathing on the main road vs. a quiet sub-road.
