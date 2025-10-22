import os
import pandas as pd

output_folder = "prophet_outputs"
def load_forecast():
    file_path = os.path.join(output_folder, "forecast_final.parquet")
    return pd.read_parquet(file_path, engine='pyarrow')
