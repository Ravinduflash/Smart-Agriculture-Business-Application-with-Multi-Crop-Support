import pandas as pd
import numpy as np

def detect_misalignment(filename):
    print(f"\n--- Detecting misalignment in {filename} ---")
    df = pd.read_csv(filename, dtype=str) # Read as string to avoid coercion issues
    
    numeric_cols = [
        'air_temp_c', 'humidity_percent', 'water_soil_temp_c', 
        'air_pressure_hpa', 'soil_moisture_raw', 'light_level_raw', 
        'rain_level_raw', 'co2_ppm', 'nh3_ppm', 'voc_ppm', 
        'nitrogen_mg_kg', 'phosphorus_mg_kg', 'potassium_mg_kg'
    ]
    
    status_keywords = ['Normal', 'Optimal', 'Low', 'High', 'Dry', 'Wet', 'Bright Light', 'Dark', 'Light Rain', 'Heavy Rain', 'Clear']
    
    misaligned_indices = []
    
    for idx, row in df.iterrows():
        is_misaligned = False
        for col in numeric_cols:
            if col in row and pd.notna(row[col]):
                val = str(row[col]).strip()
                # If a numeric column contains one of the status keywords, it's definitely misaligned
                if any(keyword.lower() in val.lower() for keyword in status_keywords):
                    is_misaligned = True
                    break
                # Also, if a numeric column contains text that is not a number and not N/A
                # Let's try to convert to float
                if val.lower() not in ['n/a', 'nan', 'none', '']:
                    try:
                        float(val)
                    except ValueError:
                        is_misaligned = True
                        break
        
        if is_misaligned:
            misaligned_indices.append(idx)
            
    if misaligned_indices:
        print(f"Found {len(misaligned_indices)} misaligned rows.")
        print(f"Sample of misaligned rows:")
        print(df.loc[misaligned_indices[:5]])
    else:
        print("No obvious column misalignment detected.")

detect_misalignment('amaranthus 3rd dataset part1.csv')
detect_misalignment('raspberry_module/amaranthus 3rd dataset part2.csv')
