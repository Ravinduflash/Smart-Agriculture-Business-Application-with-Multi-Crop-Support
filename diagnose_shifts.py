import pandas as pd
import glob

def check_shifts():
    for f in glob.glob('*.csv'):
        print(f"\n--- Checking {f} ---")
        try:
            df = pd.read_csv(f)
            
            # Use appropriate date column
            if 'timestamp' in df.columns:
                date_col = 'timestamp'
            elif 'Timestamp' in df.columns:
                date_col = 'Timestamp'
            elif 'created_at' in df.columns:
                date_col = 'created_at'
            else:
                print("No recognized date column found.")
                continue
                
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            
            # Check November dates
            df_nov = df[df[date_col].dt.month == 11]
            
            if df_nov.empty:
                print(f"No November data found in {f}.")
                min_date = df[date_col].min()
                max_date = df[date_col].max()
                print(f"Date range: {min_date} to {max_date}")
            else:
                print(f"Found {len(df_nov)} records for November in {f}.")
                print("\nSummary Statistics for November:")
                # Exclude date column for describe
                cols_to_describe = [c for c in df.columns if c != date_col and pd.api.types.is_numeric_dtype(df[c])]
                print(df_nov[cols_to_describe].describe())
                
                print("\nLooking for column shifts in the November data...")
                # We can check for NaNs or sudden type changes, but pandas might cast to object if mixed.
                # Let's print the count of non-null values for all columns
                print(df_nov.info())
        except Exception as e:
            print(f"Error reading {f}: {e}")

check_shifts()
