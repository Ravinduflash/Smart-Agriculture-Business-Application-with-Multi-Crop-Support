import csv
import os
from datetime import datetime

files = [
    "amaranthus 3rd dataset part1.csv",
    "raspberry_module/amaranthus 3rd dataset part2.csv",
    "raspberry_module/sensor_log.csv"
]

for file_path in files:
    print(f"\nAnalyzing {file_path}...")
    if not os.path.exists(file_path):
        print(f"File {file_path} not found.")
        continue
        
    dates = []
    with open(file_path, 'r') as f:
        reader = csv.reader(f)
        next(reader) # skip header
        for row in reader:
            if row:
                try:
                    # Expecting YYYY-MM-DD ...
                    date_str = row[0].split(' ')[0]
                    dates.append(date_str)
                except:
                    pass
    
    if dates:
        unique_dates = sorted(list(set(dates)))
        print(f"Unique dates: {len(unique_dates)}")
        print(f"First date: {unique_dates[0]}")
        print(f"Last date: {unique_dates[-1]}")
        # Check if November exists
        nov_dates = [d for d in unique_dates if "-11-" in d]
        if nov_dates:
            print(f"Found {len(nov_dates)} dates in November!")
            print(f"First Nov date: {nov_dates[0]}")
        else:
            print("No November dates found.")
