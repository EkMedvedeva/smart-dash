import pandas as pd
from datetime import datetime, timezone
import os
from prophet import Prophet
from prophet.serialize import model_to_json
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error
from row_loader import load_rows


output_folder = "prophet_outputs"
os.makedirs(output_folder, exist_ok=True)

print("Loading and preprocessing data...")

ROWS = load_rows()

data_for_prophet = []
for row in ROWS:
    date = datetime.fromtimestamp(row.order_date, timezone.utc)
    # Recalculate sales (divide by 100 because it's stored multiplied by 100 in row_loader)
    sales_value = row.sales / 100
    data_for_prophet.append({
        "ds": date.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None),  
        "y": sales_value
    })
data_frame_daily = pd.DataFrame(data_for_prophet)
# Aggregate (resample) by month start (Prophet expects unique ds values)
data_frame = data_frame_daily.resample("MS", on="ds").sum().reset_index()

# 1. OUTLIER DETECTION
# Identify outliers using Interquartile Range (IQR) method
def detect_outliers(df, factor=2.0):
    Q1 = df['y'].quantile(0.25)
    Q3 = df['y'].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - factor * IQR
    upper_bound = Q3 + factor * IQR       
    outliers = df[(df['y'] < lower_bound) | (df['y'] > upper_bound)]
    return outliers
outliers = detect_outliers(data_frame, factor=1.5)
print(f"\nOutliers detected: {len(outliers)}")
if len(outliers) > 0:
    print("Outlier dates and values:")
    for row in outliers.itertuples(index=False):
        print(f"  {row.ds.strftime('%Y-%m')}: ${row.y:,.2f}")

# 2. DATA VISUALIZATION
# Time series
fig, axes = plt.subplots(2, 2, figsize=(15, 10))
axes[0,0].plot(data_frame['ds'], data_frame['y'], marker='o', linewidth=2, markersize=4)
if len(outliers) > 0:
    axes[0,0].scatter(outliers['ds'], outliers['y'], color='red', s=100, alpha=0.8, zorder=5)
axes[0,0].set_title('Monthly Sales with Outliers Highlighted')
axes[0,0].set_ylabel('Sales ($)')
axes[0,0].grid(True, alpha=0.3)

# Box plot
box_plot = axes[0,1].boxplot(data_frame['y'], patch_artist=True)
box_plot['boxes'][0].set_facecolor('lightblue')
axes[0,1].set_title('Sales Distribution')
axes[0,1].set_ylabel('Sales ($)')
axes[0,1].grid(True, alpha=0.3)

# Histogram
axes[1,0].hist(data_frame['y'], bins=15, alpha=0.7, color='skyblue', edgecolor='black')
axes[1,0].set_title('Sales Distribution')
axes[1,0].set_xlabel('Sales ($)')
axes[1,0].set_ylabel('Frequency')
axes[1,0].grid(True, alpha=0.3)

# Log scale analysis
log_values = np.log1p(data_frame['y'])
axes[1,1].plot(data_frame['ds'], log_values, marker='o', linewidth=2, markersize=4)
axes[1,1].set_title('Log-Scale Sales')
axes[1,1].set_ylabel('Log(Sales + 1)')
axes[1,1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(os.path.join(output_folder, "data_analysis.png"), dpi=150, bbox_inches='tight')
plt.show(block=False)

# 3. DATA PREPROCESSING
# Builds multiple versions of the dataset for model comparison

def prepare_datasets(df):
    datasets = {}
    
    # Dictionnary 1: Original data
    datasets['original'] = df.copy()
    
    # Dictionnary 2: Log transformation
    datasets['log_transformed'] = df.copy()
    datasets['log_transformed']['y'] = np.log1p(df['y'])
    
    # Dictionnary 3: Capped outliers
    datasets['capped'] = df.copy()
    upper_cap = df['y'].quantile(0.90)
    lower_cap = df['y'].quantile(0.10)
    datasets['capped']['y'] = df['y'].clip(lower_cap, upper_cap)
    
    # Dictionnary 4: Outliers removed
    outliers_index = detect_outliers(df, factor=1.5).index
    datasets['no_outliers'] = df[~df.index.isin(outliers_index)].copy()
    
    # Dictionnary 5: Smooth using moving average
    datasets['smoothed'] = df.copy()
    datasets['smoothed']['y'] = df['y'].rolling(window=3, center=True, min_periods=1).mean()
    
    return datasets
datasets = prepare_datasets(data_frame)
print(f"\nDataset sizes:")
for name, dataset in datasets.items():
    print(f"  {name}: {len(dataset)} months")

# 4. PROPHET CONFIGURATIONS
def prophet_train(train_data, test_data, config_name, **prophet_params):
    model = Prophet(**prophet_params)
    model.fit(train_data)
    future = model.make_future_dataframe(periods=len(test_data), freq="MS")
    forecast = model.predict(future)
    test_forecast = forecast.tail(len(test_data)).reset_index(drop=True)
    test_data_reset = test_data.reset_index(drop=True)
        
    # CALCULATE METRICS    
    # MAE (Mean Absolute Error)
    mae = mean_absolute_error(test_data_reset["y"], test_forecast["yhat"])

    # RMSE (Root Mean Squared Error)
    rmse = np.sqrt(mean_squared_error(test_data_reset["y"], test_forecast["yhat"]))
        
    # MAPE (Mean Absolute Percentage Error)
    non_zero_mask = test_data_reset["y"] != 0
    if non_zero_mask.sum() > 0:
        mape_values = np.abs((test_data_reset["y"][non_zero_mask] - test_forecast["yhat"][non_zero_mask]) / test_data_reset["y"][non_zero_mask])
        mape = np.mean(mape_values) * 100
        if np.isnan(mape) or np.isinf(mape) or mape > 1000:
            mape = 999.0
    else:
        mape = 999.0
     
    return {
        'config_name': config_name,
        'model': model,
        'forecast': forecast,
        'mae': mae,
        'rmse': rmse, 
        'mape': mape
    }

# 5. MODEL TESTING
# Train and evaluate multiple Prophet configurations
print(f"\n" + "="*60)
print("TESTING PROPHET MODELS")
print("="*60)

# Simple configurations
simple_configs = {
    'basic': {
        'yearly_seasonality': True,
        'weekly_seasonality': False,
        'daily_seasonality': False,
        'uncertainty_samples': 0
    },
    'additive': {
        'yearly_seasonality': True,
        'weekly_seasonality': False,
        'daily_seasonality': False,
        'seasonality_mode': 'additive',
        'uncertainty_samples': 0
    },
    'multiplicative': {
        'yearly_seasonality': True,
        'weekly_seasonality': False,
        'daily_seasonality': False,
        'seasonality_mode': 'multiplicative',
        'uncertainty_samples': 0
    }
}

cutoff_date = "2017-09-30"
results = []

for dataset_name, dataset in datasets.items():
    print(f"\nTesting dataset: {dataset_name}")
    
    train = dataset[dataset["ds"] <= cutoff_date].copy()
    test = dataset[dataset["ds"] > cutoff_date].copy()    
    print(f"  Train: {len(train)} months, Test: {len(test)} months")

    for config_name, config in simple_configs.items():
        result = prophet_train(train, test, f"{dataset_name}_{config_name}", **config)
        if result:
            results.append(result)
            print(f"    {config_name}: MAE=${result['mae']:.2f}, RMSE=${result['rmse']:.2f}, MAPE={result['mape']:.2f}%")

# 6. SELECT BEST MODEL AND GENERATE FINAL FORECAST
if results:
    valid_results = [r for r in results if r['mape'] < 500]
    if valid_results:
        best_result = min(valid_results, key=lambda x: x['mape'])
        print(f"\nBEST MODEL: {best_result['config_name']} (MAPE: {best_result['mape']:.2f}%)")
        model_parts = best_result['config_name'].split('_')
        best_dataset_name = None
        best_config_name = None
        for dataset_name in datasets.keys():
            if best_result['config_name'].startswith(dataset_name + '_'):
                best_dataset_name = dataset_name
                best_config_name = best_result['config_name'][len(dataset_name) + 1:]
                break
        if best_dataset_name is None:
            if len(model_parts) >= 2:
                best_dataset_name = '_'.join(model_parts[:-1])  
                best_config_name = model_parts[-1]
            else:
                print("Error: Could not parse model name")
                exit()

        # FINAL FORECAST
        final_dataset = datasets[best_dataset_name]
        final_config = simple_configs[best_config_name]

        # TRAINING  
        print(f"Training final model on full {best_dataset_name} dataset...")
        final_model = Prophet(**final_config)
        final_model.fit(final_dataset)

        with open(os.path.join(output_folder, "serialized_model.json"), "w") as file:
            file.write(model_to_json(final_model))
        
        future = final_model.make_future_dataframe(periods=14, freq="MS")
        forecast = final_model.predict(future)

        available_columns = ["ds", "yhat"]
        if "yhat_lower" in forecast.columns and "yhat_upper" in forecast.columns:
            available_columns.extend(["yhat_lower", "yhat_upper"])
        
        forecast[available_columns].to_parquet(
            os.path.join(output_folder, "forecast_final.parquet"), engine='pyarrow', index=False
        )
        print(f"Saved forecast with columns: {available_columns}")
     
        # PLOTTING
        fig1 = plt.figure(figsize=(15, 8))
        
        # Main forecast
        ax1 = fig1.add_subplot(111)
        final_model.plot(forecast, ax=ax1)
        ax1.set_title(f'Final Forecast - {best_result["config_name"]}')
        ax1.grid(True, alpha=0.3)        
        plt.tight_layout()
        plt.savefig(os.path.join(output_folder, "final_forecast.png"), dpi=150, bbox_inches='tight')
        plt.show(block=False)
        
        # Components plot
        fig2 = final_model.plot_components(forecast)
        fig2.suptitle('Forecast Components')
        plt.tight_layout()
        plt.savefig(os.path.join(output_folder, "forecast_components.png"), dpi=150, bbox_inches='tight')
        plt.show(block=False)
        
        # SUMMARY
        future_only = forecast[forecast['ds'] > final_dataset['ds'].max()]
        
        print(f"\n" + "="*60)
        print("FINAL RESULTS")
        print("="*60)
        print(f"Best approach: {best_result['config_name']}")
        print(f"Model MAPE: {best_result['mape']:.2f}%")
        print(f"Future 12-month average: ${future_only['yhat'].mean():,.2f}")
        print(f"Future 12-month total: ${future_only['yhat'].sum():,.2f}")
        
        # Compare with historical data
        historical_avg = final_dataset['y'].mean()
        forecast_avg = future_only['yhat'].mean()
        print(f"\nCOMPARISON:")
        print(f"Historical monthly average: ${historical_avg:,.2f}")
        print(f"Forecasted monthly average: ${forecast_avg:,.2f}")
        print(f"Growth factor: {forecast_avg/historical_avg:.2f}x")      
        if forecast_avg > historical_avg * 5:
            print("WARNING: Forecast is >5x historical average")
        elif forecast_avg < historical_avg * 0.2:
            print("WARNING: Forecast is <20% of historical average")
        else:
            print("Forecast appears reasonable compared to historical data")        
    else:
        print("No valid models found. All models had MAPE > 500%")
        print("Consider reviewing your data quality or scaling.")
else:
    print("No successful model runs. Check your data for issues.")
plt.show()
