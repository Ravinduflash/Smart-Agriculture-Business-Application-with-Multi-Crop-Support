import csv
import re

def is_numeric(s):
    try:
        float(s)
        return True
    except ValueError:
        return False

def check_file(filename):
    print(f"Checking {filename}...")
    with open(filename, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        # Categorical column indices (0-indexed)
        # timestamp,air_temp_c,humidity_percent,water_soil_temp_c,air_pressure_hpa,air_pressure_status,soil_moisture_raw,soil_moisture_status,light_level_raw,light_level_status,rain_level_raw,rain_level_status,co2_ppm,nh3_ppm,voc_ppm,nitrogen_mg_kg,nitrogen_status,phosphorus_mg_kg,phosphorus_status,potassium_mg_kg,potassium_status
        cat_indices = [5, 7, 9, 11, 16, 18, 20]
        
        for i, row in enumerate(reader):
            if len(row) < 21:
                print(f"Line {i+2}: Short row (len {len(row)})")
                continue
            for idx in cat_indices:
                val = row[idx].strip()
                if val and val != "N/A" and is_numeric(val):
                    print(f"Line {i+2}: Potential shift at col {idx} ('{header[idx]}'). Value: '{val}'")
                    print(f"Full Row: {row}")
                    break

check_file('amaranthus 3rd dataset part1.csv')
check_file('raspberry_module/amaranthus 3rd dataset part2.csv')
