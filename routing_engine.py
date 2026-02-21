import os
import asyncio
import httpx
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def calculate_virtual_aqi(base_aqi, current_speed, free_flow_speed):
    if not current_speed or not free_flow_speed or free_flow_speed <= 0:
        return base_aqi
    
    congestion_index = current_speed / free_flow_speed
    
    if congestion_index < 0.4:
        # Exponential Penalty: 1/index
        multiplier = 1 / congestion_index
        return base_aqi * multiplier
    elif congestion_index > 0.8:
        # Cleanliness Bonus
        return base_aqi * 0.9
    else:
        return base_aqi

async def get_nearest_aqi(lat, lon):
    try:
        # Use PostGIS to find the nearest sensor measurement from the last 30 mins
        # POINT(lon lat) for PostGIS
        rpc_result = supabase.rpc('get_nearest_sensor_data', {
            'point_lon': lon,
            'point_lat': lat
        }).execute()
        
        if rpc_result.data:
            return rpc_result.data[0].get('pm25', 60)
    except Exception as e:
        # Fallback if RPC isn't setup exactly or fails
        res = supabase.table("sensor_data").select("pm25").order("timestamp", desc=True).limit(1).execute()
        if res.data:
            return res.data[0]['pm25']
    return 60

async def get_segment_traffic(lat, lon):
    url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?point={lat},{lon}&unit=KMPH&key={TOMTOM_API_KEY}"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            if response.status_code == 200:
                data = response.json()
                flow = data.get("flowSegmentData", {})
                return flow.get("currentSpeed"), flow.get("freeFlowSpeed")
        except:
            pass
    return None, None

async def evaluate_route_exposure(points, travel_time_seconds):
    # Sample points roughly every 500m
    # TomTom routes often have many points; we skip to keep API usage sane in this MVP phase
    step = max(1, len(points) // 10) 
    sample_points = points[::step]
    
    virtual_aqis = []
    
    tasks = []
    for p in sample_points:
        lat, lon = p['latitude'], p['longitude']
        tasks.append(asyncio.gather(get_nearest_aqi(lat, lon), get_segment_traffic(lat, lon)))
    
    results = await asyncio.gather(*tasks)
    
    for base_aqi, traffic in results:
        cur_speed, free_speed = traffic
        v_aqi = calculate_virtual_aqi(base_aqi, cur_speed, free_speed)
        virtual_aqis.append(v_aqi)
        
    if not virtual_aqis:
        return 60
        
    # Exposure is the average virtual AQI over the sampled route
    return sum(virtual_aqis) / len(virtual_aqis)

async def get_clean_route(origin_lat, origin_lon, dest_lat, dest_lon):
    # Fetch 3 route alternatives from TomTom
    url = f"https://api.tomtom.com/routing/1/calculateRoute/{origin_lat},{origin_lon}:{dest_lat},{dest_lon}/json?key={TOMTOM_API_KEY}&maxAlternatives=2&routeType=fastest"
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code != 200:
            return {"error": "Failed to fetch routes"}
            
        data = response.json()
        routes_data = data.get("routes", [])
        
        evaluated_routes = []
        for r in routes_data:
            summary = r['summary']
            points = r['legs'][0]['points']
            exposure = await evaluate_route_exposure(points, summary['travelTimeInSeconds'])
            
            evaluated_routes.append({
                "time": summary['travelTimeInSeconds'],
                "exposure": exposure,
                "points": points
            })
            
        # Sort by exposure for "cleanest" and time for "fastest"
        fastest = min(evaluated_routes, key=lambda x: x['time'])
        cleanest = min(evaluated_routes, key=lambda x: x['exposure'])
        
        health_saving = 0
        if fastest['exposure'] > cleanest['exposure']:
            health_saving = ((fastest['exposure'] - cleanest['exposure']) / fastest['exposure']) * 100
            
        return {
            "fastest": {"time": fastest['time'], "exposure": round(fastest['exposure'], 2)},
            "cleanest": {"time": cleanest['time'], "exposure": round(cleanest['exposure'], 2)},
            "health_saving_pct": f"{health_saving:.1f}%"
        }

async def verify():
    print("--- 🛣️ AIRnext Production Test: Anna Nagar to T. Nagar ---")
    # Anna Nagar to T. Nagar
    result = await get_clean_route(13.0850, 80.2101, 13.0418, 80.2341)
    import json
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(verify())
