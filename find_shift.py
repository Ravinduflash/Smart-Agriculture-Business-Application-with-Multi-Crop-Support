import pandas as pd
import numpy as np

def find_shift(filename):
    print(f"\n--- Analyzing {filename} ---")
    try:
        df = pd.read_csv(filename)
        
        # We assume first column is timestamp
        if 'timestamp' not in df.columns:
            print("No timestamp column")
            return
            
        print(f"Total rows: {len(df)}")
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        
        # Find where NaNs or sudden shifts occur.
        # A common symptom of a shift is that a normally numeric column suddenly has string values, 
        # or values go completely out of range. Let's look for "N/A" strings in numeric columns.
        
        # Read it as text to check for 'N/A' easily without coercion
        df_raw = pd.read_csv(filename, dtype=str)
        
        # Check rows where a usually numeric column has unexpected string that is NOT 'N/A' 
        # Or look for where the shift happened. Let's just print a few rows around November or where NaNs start to increase.
        nov_data = df[df['timestamp'].dt.month == 11]
        if not nov_data.empty:
            print(f"November data found: {len(nov_data)} rows")
            
            # Print a random sample from November
            print("Sample from November:")
            print(nov_data.head())
        else:
            print("No November data.")
            # Let's find rows where a shift is obvious. 
            # E.g., air_temp_c > 100 (if it got shifted with pressure or something)
            # Or air_pressure_hpa < 100
            
            numeric_cols = ['air_temp_c', 'humidity_percent', 'air_pressure_hpa', 'co2_ppm']
            for col in numeric_cols:
                if col in df.columns:
                    # Convert to numeric, errors='coerce' turns non-convertible to NaN
                    numeric_series = pd.to_numeric(df[col], errors='coerce')
                    # Find where it was valid but is now out of typical bounds
                    if col == 'air_temp_c':
                        shifted = df[(numeric_series > 100) | (numeric_series < -10)]
                        if not shifted.empty:
                            print(f"Possible shift found using {col} (out of bounds):")
                            print(shifted.head())
                            break
                    elif col == 'air_pressure_hpa':
                        shifted = df[(numeric_series < 800) | (numeric_series > 1200)]
                        if not shifted.empty:
                            print(f"Possible shift found using {col} (out of bounds):")
                            print(shifted.head())
                            break

    except Exception as e:
        print(f"Error: {e}")

find_shift('amaranthus 3rd dataset part1.csv')
find_shift('raspberry_module/amaranthus 3rd dataset part2.csv')

