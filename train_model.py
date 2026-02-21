import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
import os

def generate_synthetic_data(n_rows=1000):
    np.random.seed(42)
    
    # 1. Features
    hour = np.random.randint(0, 24, n_rows)
    day_of_week = np.random.randint(0, 7, n_rows)
    # congestion_index (0.1 to 1.0)
    congestion_index = np.random.uniform(0.1, 1.0, n_rows)
    humidity = np.random.uniform(30, 90, n_rows)
    wind_speed = np.random.uniform(0, 25, n_rows)
    
    # 2. Target (PM 2.5) Generation
    # Base AQI
    pm25 = 60.0 * np.ones(n_rows)
    
    # Rush Hour Penalty (+80 during 08:00-10:00 and 17:00-20:00)
    rush_hour_mask = ((hour >= 8) & (hour <= 10)) | ((hour >= 17) & (hour <= 20))
    pm25[rush_hour_mask] += 80.0
    
    # Congestion Penalty: exponential increase as congestion drops below 0.5
    # (Congestion index 1.0 = Free flow, 0.1 = Gridlock)
    congestion_penalty = np.where(
        congestion_index < 0.5,
        100.0 * (np.exp(0.5 - congestion_index) - 1),
        0
    )
    pm25 += congestion_penalty
    
    # Environmental Noise
    pm25 += (humidity * 0.1) - (wind_speed * 1.5) + np.random.normal(0, 5, n_rows)
    
    # Ensure PM2.5 isn't negative
    pm25 = np.maximum(pm25, 0)
    
    df = pd.DataFrame({
        'hour': hour,
        'day_of_week': day_of_week,
        'congestion_index': congestion_index,
        'humidity': humidity,
        'wind_speed': wind_speed,
        'pm25': pm25
    })
    
    return df

def train_and_save_model():
    print("Generating synthetic dataset...")
    df = generate_synthetic_data(1000)
    
    X = df[['hour', 'day_of_week', 'congestion_index', 'humidity', 'wind_speed']]
    y = df['pm25']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print("Training XGBRegressor...")
    model = xgb.XGBRegressor(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=5,
        objective='reg:squarederror',
        random_state=42
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    preds = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    print(f"Model Training Complete. RMSE: {rmse:.2f}")
    
    # Export model
    model_path = "aqi_model.json"
    model.save_model(model_path)
    print(f"Model saved to {model_path}")

if __name__ == "__main__":
    train_and_save_model()
