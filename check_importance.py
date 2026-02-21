import xgboost as xgb
import matplotlib.pyplot as plt
import os

def check_importance():
    MODEL_PATH = "aqi_model.json"
    if not os.path.exists(MODEL_PATH):
        print("Error: aqi_model.json not found.")
        return

    # Load the model
    model = xgb.XGBRegressor()
    model.load_model(MODEL_PATH)

    # Note: We need to set the feature names manually because we saved the model as JSON
    # and XGBoost Regressor doesn't always preserve them in a way accessible via get_score
    # without re-specifying or using the booster.
    feature_names = ['hour', 'day_of_week', 'congestion_index', 'humidity', 'wind_speed']
    model.get_booster().feature_names = feature_names

    # 1. Numerical Importance (Gain)
    # Gain measures the relative contribution of the corresponding feature to the model 
    # by calculating each feature's contribution for each tree in the model.
    importance_gain = model.get_booster().get_score(importance_type='gain')
    
    # 2. Numerical Importance (Weight)
    # Weight number of times a feature is used to split the data across all trees.
    importance_weight = model.get_booster().get_score(importance_type='weight')

    print("--- Feature Importance (Gain) ---")
    sorted_gain = sorted(importance_gain.items(), key=lambda x: x[1], reverse=True)
    for feature, score in sorted_gain:
        print(f"{feature:20}: {score:.4f}")

    print("\n--- Feature Importance (Weight/Frequency) ---")
    sorted_weight = sorted(importance_weight.items(), key=lambda x: x[1], reverse=True)
    for feature, score in sorted_weight:
        print(f"{feature:20}: {score:.4f}")

    # Plotting
    plt.figure(figsize=(10, 6))
    xgb.plot_importance(model, importance_type='gain', title='Feature Importance (Gain)')
    plt.tight_layout()
    plt.savefig("feature_importance_gain.png")
    
    plt.figure(figsize=(10, 6))
    xgb.plot_importance(model, importance_type='weight', title='Feature Importance (Weight)')
    plt.tight_layout()
    plt.savefig("feature_importance_weight.png")

    print("\nPlots saved to 'feature_importance_gain.png' and 'feature_importance_weight.png'")

if __name__ == "__main__":
    check_importance()
