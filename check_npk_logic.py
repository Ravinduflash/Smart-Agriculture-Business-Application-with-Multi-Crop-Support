import csv

def check_npk_logic(filename):
    print(f"Checking NPK logic in {filename}...")
    # Thresholds from script:
    # N: low 60, optimal 120 -> status = "Low" if < 60, "Optimal" if <= 120, else "High"
    # P: low 25, optimal 50
    # K: low 50, optimal 100
    
    thresholds = {
        'N': {'low': 60, 'opt': 120, 'val_idx': 15, 'stat_idx': 16},
        'P': {'low': 25, 'opt': 50, 'val_idx': 17, 'stat_idx': 18},
        'K': {'low': 50, 'opt': 100, 'val_idx': 19, 'stat_idx': 20}
    }

    with open(filename, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        for i, row in enumerate(reader):
            if len(row) < 21: continue
            for nutrient, config in thresholds.items():
                val_str = row[config['val_idx']].strip()
                stat = row[config['stat_idx']].strip()
                if val_str == "N/A" or stat == "N/A": continue
                try:
                    val = float(val_str)
                    expected_stat = ""
                    if val < config['low']: expected_stat = "Low"
                    elif val <= config['opt']: expected_stat = "Optimal"
                    else: expected_stat = "High"
                    
                    if stat != expected_stat:
                        print(f"Line {i+2}: {nutrient} value {val} has status '{stat}', expected '{expected_stat}'")
                except ValueError:
                    pass

check_npk_logic('amaranthus 3rd dataset part1.csv')
check_npk_logic('raspberry_module/amaranthus 3rd dataset part2.csv')
