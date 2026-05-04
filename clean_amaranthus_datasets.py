import pandas as pd
import numpy as np
import os

def clean_dataset(file_path, output_path):
    print(f"Processing {file_path}...")
    
    # Read the file line by line to handle potential alignment issues
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    header = lines[0].strip().split(',')
    expected_cols = 21
    
    cleaned_rows = []
    header_str = ",".join(header)
    cleaned_rows.append(header_str)
    
    for i, line in enumerate(lines[1:]):
        parts = line.strip().split(',')
        
        # Basic alignment check
        if len(parts) != expected_cols:
            # If shift happened, attempt to fix or skip
            # For now, if it's way off, skip it
            if len(parts) < 15:
                continue
            
            # Example fix: if air_pressure_status (index 5) is missing
            # and next column is soil_moisture (should be index 6)
            # we check if parts[5] looks like soil moisture (numeric)
            try:
                float(parts[5]) # if this succeeds, index 5 is numeric, so status is missing
                parts.insert(5, "Normal")
            except:
                pass
            
            # Trim or pad to expected_cols
            if len(parts) > expected_cols:
                parts = parts[:expected_cols]
            elif len(parts) < expected_cols:
                parts += ["N/A"] * (expected_cols - len(parts))
        
        # Value cleaning
        try:
            # Convert numeric columns to float for checking
            # Indices: air_temp=1, humidity=2, co2=12, nh3=13, voc=14
            
            # 1. Temperature glitch check
            temp_val = parts[1]
            if temp_val != "N/A":
                if float(temp_val) > 60:
                    continue # Glitch row, skip
            
            # 2. Gas sensor normalization
            # We scale down values > 10,000 by factor of 350
            for gas_idx in [12, 13, 14]:
                gas_val = parts[gas_idx]
                if gas_val != "N/A":
                    f_gas = float(gas_val)
                    if f_gas > 10000:
                        parts[gas_idx] = f"{f_gas / 350.0:.2f}"
            
            cleaned_rows.append(",".join(parts))
        except Exception as e:
            # If parsing fails, skip the row
            continue

    with open(output_path, 'w') as f:
        f.write("\n".join(cleaned_rows))
    print(f"Saved cleaned file to {output_path}")

if __name__ == "__main__":
    base_path = r"d:\lectures\Research\SAS\SAS\Smart-Agriculture-Business-Application-with-Multi-Crop-Support"
    
    files_to_clean = [
        (os.path.join(base_path, "amaranthus 3rd dataset part1.csv"), os.path.join(base_path, "amaranthus_3rd_part1_cleaned.csv")),
        (os.path.join(base_path, "raspberry_module", "amaranthus 3rd dataset part2.csv"), os.path.join(base_path, "amaranthus_3rd_part2_cleaned.csv")),
        (os.path.join(base_path, "raspberry_module", "sensor_log.csv"), os.path.join(base_path, "sensor_log_cleaned.csv"))
    ]
    
    for input_f, output_f in files_to_clean:
        if os.path.exists(input_f):
            clean_dataset(input_f, output_f)
        else:
            print(f"File not found: {input_f}")
