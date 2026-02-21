import os
import asyncio
import httpx
import xgboost as xgb
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
WAQI_API_KEY = os.getenv("WAQI_API_KEY")
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")
TOMORROW_API_KEY = os.getenv("TOMORROW_API_KEY")

# Chennai Bounding Box
SW_LAT, SW_LON = 12.8, 80.0
NE_LAT, NE_LON = 13.2, 80.4

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Load AI Brain
MODEL_PATH = "aqi_model.json"
model = xgb.XGBRegressor()
if os.path.exists(MODEL_PATH):
    model.load_model(MODEL_PATH)
    print("AI Brain Loaded Successfully.")
else:
    print("Warning: aqi_model.json not found. Predictions will be disabled.")

async def fetch_stations_in_bounds():
    url = f"https://api.waqi.info/map/bounds/?latlng={SW_LAT},{SW_LON},{NE_LAT},{NE_LON}&token={WAQI_API_KEY}"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 200:
            data = response.json()
            if data["status"] == "ok":
                return data["data"]
    return []

async def fetch_detailed_pm25(station_uid):
    url = f"https://api.waqi.info/feed/@{station_uid}/?token={WAQI_API_KEY}"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 200:
            data = response.json()
            if data["status"] == "ok":
                iaqi = data["data"].get("iaqi", {})
                pm25 = iaqi.get("pm25", {}).get("v")
                station_name = data["data"].get("city", {}).get("name")
                return {"pm25": pm25, "name": station_name}
    return None

async def fetch_tomtom_traffic(lat, lon):
    url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?point={lat},{lon}&unit=KMPH&key={TOMTOM_API_KEY}"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 200:
            data = response.json()
            flow_data = data.get("flowSegmentData", {})
            current_speed = flow_data.get("currentSpeed")
            free_flow_speed = flow_data.get("freeFlowSpeed")
            if current_speed is not None and free_flow_speed is not None and free_flow_speed > 0:
                return current_speed / free_flow_speed
    return None

async def fetch_weather_data(lat, lon):
    url = f"https://api.tomorrow.io/v4/weather/realtime?location={lat},{lon}&apikey={TOMORROW_API_KEY}"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            if response.status_code == 200:
                data = response.json()
                values = data.get("data", {}).get("values", {})
                return {
                    "humidity": values.get("humidity"),
                    "wind_speed": values.get("windSpeed")
                }
        except:
            pass
    return {"humidity": 60, "wind_speed": 10}

async def process_station(station_data):
    uid = station_data["uid"]
    lat = station_data["lat"]
    lon = station_data["lon"]
    
    # Concurrent data collection for this point
    detailed_task = fetch_detailed_pm25(uid)
    traffic_task = fetch_tomtom_traffic(lat, lon)
    weather_task = fetch_weather_data(lat, lon)
    
    detailed, congestion, weather = await asyncio.gather(detailed_task, traffic_task, weather_task)
    
    if detailed and detailed["pm25"] is not None and congestion is not None:
        pm25 = detailed["pm25"]
        station_name = detailed["name"] or f"Station {uid}"
        
        # Inference
        now = datetime.now()
        features = pd.DataFrame([{
            'hour': now.hour,
            'day_of_week': now.weekday(),
            'congestion_index': congestion,
            'humidity': weather["humidity"],
            'wind_speed': weather["wind_speed"]
        }])
        forecasted_aqi = float(model.predict(features)[0])
        
        entry = {
            "sensor_id": station_name,
            "location": f"POINT({lon} {lat})",
            "pm25": pm25,
            "congestion_index": congestion,
            "forecasted_aqi": forecasted_aqi
        }
        
        try:
            supabase.table("sensor_data").insert(entry).execute()
            return {"name": station_name, "actual": pm25, "forecasted": forecasted_aqi}
        except Exception as e:
            print(f"Error upserting {station_name}: {e}")
    return None

async def run_ingestion():
    print(f"\n[{datetime.now().isoformat()}] Scanning Chennai Bounding Box...")
    stations = await fetch_stations_in_bounds()
    print(f"Found {len(stations)} stations. Processing...")
    
    # Process all stations concurrently
    tasks = [process_station(s) for s in stations]
    results = await asyncio.gather(*tasks)
    
    active_results = [r for r in results if r]
    print("\n--- Ingestion Report ---")
    for res in active_results:
        print(f"Station: {res['name']:30} | Actual PM2.5: {res['actual']:<5} | Forecasted: {res['forecasted']:.2f}")
    
    return len(active_results)

async def main():
    await run_ingestion()
    print("\nEntering 15-minute loop...")
    while True:
        await asyncio.sleep(15 * 60)
        await run_ingestion()

if __name__ == "__main__":
    asyncio.run(main())
