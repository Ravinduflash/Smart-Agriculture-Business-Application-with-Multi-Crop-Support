import csv
import os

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
        
    with open(file_path, 'r') as f:
        reader = csv.reader(f)
        header = next(reader)
        expected_count = len(header)
        print(f"Header count: {expected_count}")
        
        line_no = 2
        variations = {}
        for row in reader:
            count = len(row)
            if count != expected_count:
                if count not in variations:
                    variations[count] = []
                variations[count].append(line_no)
            line_no += 1
            
        if not variations:
            print("All rows have consistent column counts.")
        else:
            for count, lines in variations.items():
                print(f"Found {len(lines)} rows with {count} columns (expected {expected_count}).")
                print(f"First 5 lines: {lines[:5]}")
