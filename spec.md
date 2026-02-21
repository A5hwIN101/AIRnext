# AIRnext Spec Sheet - 15-Hour MVP Build

## Intent
Build a real-time, street-level air quality forecasting platform for Chennai. This is a Jack Roberts style "Vibe Coding" project. High impact, high fidelity, zero fluff.

## The Stack (B.L.A.S.T System)
- **Backbone**: Supabase (Postgres + Real-time).
- **Logic**: Python-based asynchronous pollers (FastAPI) for data ingestion.
- **AI**: XGBoost for $PM_{2.5}$ forecasting based on traffic congestion.
- **Stitch**: Google Stitch for high-fidelity UI components.
- **Testing**: End-to-end automated testing for data flow.

## External APIs
- **AQI**: WAQI (aqicn.org) API.
- **Traffic**: TomTom Traffic Flow API.
- **Weather**: Tomorrow.io (1km grid).

## Database Schema (Supabase)
### Table: `sensor_data`
- `id`: uuid (primary key)
- `timestamp`: timestamptz (default: now())
- `sensor_id`: text
- `location`: geometry(point, 4326)
- `pm25`: float4
- `congestion_index`: float4 (Current Speed / Free Flow Speed)
- `forecasted_aqi`: float4 (Predicted by XGBoost)

### Table: `route_logs`
- `id`: uuid (primary key)
- `timestamp`: timestamptz (default: now())
- `origin_name`: text
- `destination_name`: text
- `origin_location`: geometry(point, 4326)
- `destination_location`: geometry(point, 4326)
- `route_geometry`: geometry(linestring, 4326)
- `exposure_score`: float4

## Core Tasks
1. **Ingestion**: Create pollers to fetch WAQI and TomTom data every 15 minutes.
2. **Prediction**: Train a lightweight XGBoost model on the stored data.
3. **Routing**: Calculate exposure scores for 3 route alternatives from TomTom.
4. **UI**: Dark-themed Mapbox dashboard with live overlays.

## Rules for Agent
- Follow `spec.md` exactly.
- Build in small, testable chunks.
- Commit to GitHub after every successful chunk.
- If a step fails, do not ignore; halt and ask for feedback.
