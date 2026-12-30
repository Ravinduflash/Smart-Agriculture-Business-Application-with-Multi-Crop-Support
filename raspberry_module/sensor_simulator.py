"""
Smart Agriculture Sensor Simulator
==================================
This script simulates sensor data for testing when the Raspberry Pi is unavailable.
It generates realistic random sensor readings and uploads them to Firestore.

Usage:
    python sensor_simulator.py

The script will send data every 5 minutes (300 seconds) by default.
Press Ctrl+C to stop the simulation.
"""

import os
import random
import time
from datetime import datetime
import requests
import json

# =================================================================================
# --- CONFIGURATION ---
# =================================================================================

# --- Cloud Functions Configuration ---
CLOUD_FUNCTION_INGEST_URL = "https://asia-south1-gen-lang-client-0092156800.cloudfunctions.net/ingest_sensor_data"
CLOUD_FUNCTION_GET_CONFIG_URL = "https://asia-south1-gen-lang-client-0092156800.cloudfunctions.net/get_pi_config"

# --- Raspberry Pi Configuration ---
PI_ID = "raspberry_pi_01"  # Unique identifier for this Raspberry Pi

# --- Simulation Configuration ---
CROP_ID = "crop_1762085977354"  # Use your newly created sample crop profile ID
DATA_INTERVAL_SECONDS = 30  # Send data every 30 seconds for testing (was 300 for 5 minutes)

# --- Realistic Sensor Value Ranges ---
# These ranges are based on typical values from your real sensor script
SENSOR_RANGES = {
    # Temperature ranges (Celsius) - typical tropical climate
    'air_temp_c': {'min': 24.0, 'max': 35.0, 'optimal': 28.5},
    
    # Humidity ranges (%) - tropical humidity levels
    'humidity_percent': {'min': 60.0, 'max': 95.0, 'optimal': 75.0},
    
    # Water/Soil temperature (Celsius) - usually cooler than air
    'water_soil_temp_c': {'min': 22.0, 'max': 30.0, 'optimal': 26.0},
    
    # Air pressure (hPa) - calibrated values for Sri Lanka
    'air_pressure_hpa': {'min': 1005.0, 'max': 1020.0, 'optimal': 1010.0},
    
    # Soil moisture (raw ADC values) - lower is wetter
    'soil_moisture_raw': {'min': 11922, 'max': 25570, 'optimal': 16000},
    
    # Light level (raw ADC values) - lower is brighter
    'light_level_raw': {'min': 3000, 'max': 25000, 'optimal': 8000},
    
    # Rain level (raw ADC values) - lower is more rain
    'rain_level_raw': {'min': 10000, 'max': 26040, 'optimal': 25000},
    
    # Gas sensor readings (ppm)
    'co2_ppm': {'min': 350.0, 'max': 800.0, 'optimal': 450.0},
    'nh3_ppm': {'min': 0.5, 'max': 5.0, 'optimal': 1.5},
    'voc_ppm': {'min': 0.1, 'max': 2.0, 'optimal': 0.5},
    
    # NPK sensor readings (mg/kg) - based on Amaranthus thresholds
    'nitrogen_mg_kg': {'min': 40, 'max': 150, 'optimal': 90},
    'phosphorus_mg_kg': {'min': 15, 'max': 70, 'optimal': 35},
    'potassium_mg_kg': {'min': 30, 'max': 120, 'optimal': 75}
}

# Thresholds for status interpretation (from original script)
AIR_PRESSURE_THRESHOLDS = {"low": 1005, "high": 1015}
SOIL_THRESHOLDS = {"low": 23000, "optimal": 16000}
LDR_VERY_DARK = 22000
LDR_LOW_LIGHT = 17000
LDR_MEDIUM_LIGHT = 8000
RAIN_DRY = 25000
RAIN_LIGHT = 18000
RAIN_MODERATE = 14000
NPK_THRESHOLDS = {
    "N": {"low": 60, "optimal": 120},
    "P": {"low": 25, "optimal": 50},
    "K": {"low": 50, "optimal": 100}
}

# =================================================================================
# --- HELPER FUNCTIONS ---
# =================================================================================

def generate_realistic_value(key, previous_value=None, change_rate=0.1):
    """
    Generate a realistic sensor value with smooth transitions.
    
    Args:
        key: Sensor type key from SENSOR_RANGES
        previous_value: Previous sensor reading (for smooth transitions)
        change_rate: Maximum percentage change from previous value (0.1 = 10%)
    
    Returns:
        A realistic sensor value
    """
    ranges = SENSOR_RANGES[key]
    
    if previous_value is None:
        # First reading - use optimal value with some randomness
        base_value = ranges['optimal']
        variation = (ranges['max'] - ranges['min']) * 0.15
        return round(random.uniform(base_value - variation, base_value + variation), 2)
    
    # Subsequent readings - smooth transition from previous value
    max_change = abs(previous_value * change_rate)
    new_value = previous_value + random.uniform(-max_change, max_change)
    
    # Ensure value stays within realistic bounds
    new_value = max(ranges['min'], min(ranges['max'], new_value))
    
    # Round based on sensor type
    if key in ['nitrogen_mg_kg', 'phosphorus_mg_kg', 'potassium_mg_kg', 
               'soil_moisture_raw', 'light_level_raw', 'rain_level_raw']:
        return int(round(new_value))
    else:
        return round(new_value, 2)


def get_air_pressure_status(pressure):
    """Interpret air pressure reading"""
    if pressure < AIR_PRESSURE_THRESHOLDS["low"]:
        return "Low (Unsettled)"
    elif pressure > AIR_PRESSURE_THRESHOLDS["high"]:
        return "High (Stable)"
    else:
        return "Normal"


def get_soil_moisture_status(raw_value):
    """Interpret soil moisture reading"""
    if raw_value > SOIL_THRESHOLDS["low"]:
        return "Dry"
    elif raw_value > SOIL_THRESHOLDS["optimal"]:
        return "Optimal"
    else:
        return "Wet"


def get_light_level_status(raw_value):
    """Interpret light level reading"""
    if raw_value > LDR_VERY_DARK:
        return "Very Dark"
    elif raw_value > LDR_LOW_LIGHT:
        return "Low Light"
    elif raw_value > LDR_MEDIUM_LIGHT:
        return "Medium Light"
    else:
        return "Bright Light"


def get_rain_level_status(raw_value):
    """Interpret rain sensor reading"""
    if raw_value > RAIN_DRY:
        return "Dry"
    elif raw_value > RAIN_LIGHT:
        return "Light Rain"
    elif raw_value > RAIN_MODERATE:
        return "Moderate Rain"
    else:
        return "Heavy Rain"


def get_npk_status(nutrient, value):
    """Interpret NPK sensor reading"""
    if value < NPK_THRESHOLDS[nutrient]["low"]:
        return "Low"
    elif value <= NPK_THRESHOLDS[nutrient]["optimal"]:
        return "Optimal"
    else:
        return "High"


# =================================================================================
# --- CLOUD FUNCTIONS INTEGRATION ---
# =================================================================================

def get_pi_config():
    """
    Fetch the active crop profile ID from Cloud Function.
    This replaces direct Firestore reads.
    """
    try:
        payload = {
            "data": {
                "pi_id": PI_ID
            }
        }
        
        response = requests.post(
            CLOUD_FUNCTION_GET_CONFIG_URL,
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            config = result.get('result', {})
            crop_id = config.get('activeCropProfileId', '')
            print(f"✓ Retrieved crop profile ID from Cloud Function: {crop_id}")
            return crop_id
        else:
            print(f"✗ Failed to get Pi config. Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ Error fetching Pi config: {e}")
        return None


def send_to_cloud_function(sensor_data):
    """
    Upload sensor data via Cloud Function instead of direct Firestore write.
    This is the modern, scalable approach.
    """
    try:
        # A cold Cloud Function start can take well over 10 s; allow for it so
        # the first request of a run does not abort the whole upload.
        response = requests.post(
            CLOUD_FUNCTION_INGEST_URL,
            json=sensor_data,
            headers={'Content-Type': 'application/json'},
            timeout=60
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                doc_id = result.get('document_id', 'unknown')
                print(f"✓ Data sent to Cloud Function. Document ID: {doc_id}")
                return True
            else:
                print(f"✗ Cloud Function returned error: {result.get('error', 'Unknown error')}")
                return False
        else:
            print(f"✗ Failed to send data. Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("✗ Request timeout - Cloud Function took too long to respond")
        return False
    except requests.exceptions.ConnectionError:
        print("✗ Connection error - Check your internet connection")
        return False
    except Exception as e:
        print(f"✗ Error sending data to Cloud Function: {e}")
        return False


# =================================================================================
# --- SENSOR SIMULATION ---
# =================================================================================

class SensorSimulator:
    """Simulates all sensor readings with realistic values"""
    
    def __init__(self):
        # Store previous values for smooth transitions
        self.previous_values = {}
    
    def generate_sensor_data(self):
        """Generate a complete set of simulated sensor readings"""
        
        # Generate raw sensor values with smooth transitions
        air_temp = generate_realistic_value('air_temp_c', 
                                            self.previous_values.get('air_temp_c'))
        humidity = generate_realistic_value('humidity_percent', 
                                           self.previous_values.get('humidity_percent'))
        water_soil_temp = generate_realistic_value('water_soil_temp_c', 
                                                   self.previous_values.get('water_soil_temp_c'))
        air_pressure = generate_realistic_value('air_pressure_hpa', 
                                               self.previous_values.get('air_pressure_hpa'))
        soil_moisture = generate_realistic_value('soil_moisture_raw', 
                                                self.previous_values.get('soil_moisture_raw'))
        light_level = generate_realistic_value('light_level_raw', 
                                              self.previous_values.get('light_level_raw'))
        rain_level = generate_realistic_value('rain_level_raw', 
                                             self.previous_values.get('rain_level_raw'))
        co2 = generate_realistic_value('co2_ppm', 
                                       self.previous_values.get('co2_ppm'))
        nh3 = generate_realistic_value('nh3_ppm', 
                                       self.previous_values.get('nh3_ppm'))
        voc = generate_realistic_value('voc_ppm', 
                                       self.previous_values.get('voc_ppm'))
        nitrogen = generate_realistic_value('nitrogen_mg_kg', 
                                          self.previous_values.get('nitrogen_mg_kg'))
        phosphorus = generate_realistic_value('phosphorus_mg_kg', 
                                             self.previous_values.get('phosphorus_mg_kg'))
        potassium = generate_realistic_value('potassium_mg_kg', 
                                            self.previous_values.get('potassium_mg_kg'))
        
        # Update previous values for next iteration
        self.previous_values.update({
            'air_temp_c': air_temp,
            'humidity_percent': humidity,
            'water_soil_temp_c': water_soil_temp,
            'air_pressure_hpa': air_pressure,
            'soil_moisture_raw': soil_moisture,
            'light_level_raw': light_level,
            'rain_level_raw': rain_level,
            'co2_ppm': co2,
            'nh3_ppm': nh3,
            'voc_ppm': voc,
            'nitrogen_mg_kg': nitrogen,
            'phosphorus_mg_kg': phosphorus,
            'potassium_mg_kg': potassium
        })
        
        # Build complete sensor data dictionary with status interpretations
        sensor_data = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'crop_id': CROP_ID,
            'air_temp_c': air_temp,
            'humidity_percent': humidity,
            'water_soil_temp_c': water_soil_temp,
            'air_pressure_hpa': air_pressure,
            'air_pressure_status': get_air_pressure_status(air_pressure),
            'soil_moisture_raw': soil_moisture,
            'soil_moisture_status': get_soil_moisture_status(soil_moisture),
            'light_level_raw': light_level,
            'light_level_status': get_light_level_status(light_level),
            'rain_level_raw': rain_level,
            'rain_level_status': get_rain_level_status(rain_level),
            'co2_ppm': co2,
            'nh3_ppm': nh3,
            'voc_ppm': voc,
            'nitrogen_mg_kg': nitrogen,
            'nitrogen_status': get_npk_status('N', nitrogen),
            'phosphorus_mg_kg': phosphorus,
            'phosphorus_status': get_npk_status('P', phosphorus),
            'potassium_mg_kg': potassium,
            'potassium_status': get_npk_status('K', potassium)
        }
        
        return sensor_data
    
    def print_sensor_data(self, data):
        """Print sensor data to console in a readable format"""
        print("\n" + "=" * 60)
        print(f"SIMULATED Sensor Readings at {data['timestamp']}")
        print("=" * 60)
        print(f"Crop ID: {data['crop_id']}")
        print(f"Air Temperature: {data['air_temp_c']} °C")
        print(f"Air Humidity: {data['humidity_percent']} %")
        print(f"Water/Soil Temperature: {data['water_soil_temp_c']} °C")
        print(f"Air Pressure: {data['air_pressure_hpa']} hPa (Status: {data['air_pressure_status']})")
        print(f"Soil Moisture: {data['soil_moisture_raw']} (Status: {data['soil_moisture_status']})")
        print(f"Light Level: {data['light_level_raw']} (Status: {data['light_level_status']})")
        print(f"Rain Level: {data['rain_level_raw']} (Status: {data['rain_level_status']})")
        print(f"Nitrogen (N): {data['nitrogen_mg_kg']} mg/kg (Status: {data['nitrogen_status']})")
        print(f"Phosphorus (P): {data['phosphorus_mg_kg']} mg/kg (Status: {data['phosphorus_status']})")
        print(f"Potassium (K): {data['potassium_mg_kg']} mg/kg (Status: {data['potassium_status']})")
        print(f"CO2: {data['co2_ppm']} ppm | NH3: {data['nh3_ppm']} ppm | VOC: {data['voc_ppm']} ppm")
        print("-" * 60)


# =================================================================================
# --- MAIN APPLICATION ---
# =================================================================================

# Replay sources.
#
# 'pi' is the default: the Pi's local CSV is the authoritative record with all
# 13 channels, whereas the ThingSpeak free tier caps a channel at 8 fields, so
# replaying that export leaves air pressure, rain and the three gas channels
# empty on the dashboard. The chosen window is from the D3a deployment, which
# has correctly-scaled gas readings and non-zero NPK throughout — unlike the
# October tail (NPK reads zero) or D1/D2 (gas channels ~150x out of range).
BACKFILL_SOURCES = {
    "pi": {
        "path": ("..", "amaranthus_3rd_part1_cleaned.csv"),
        "window": ("2025-08-13 17:22:00", "2025-08-14 17:35:00"),
        "note": "Pi log, D3a window — all 13 channels, CO2 225-644 ppm, "
                "N 2-23 / P 52-101 / K 45-94 mg/kg",
    },
    "pi_latest": {
        "path": ("..", "sensor_log_cleaned.csv"),
        "window": None,          # most recent rows
        "note": "Pi log tail (October deployment; NPK reads zero)",
    },
    "thingspeak": {
        "path": ("..", "thingspeak", "thingspeak_mapped.csv"),
        "window": ("2025-07-23 15:35:00", "2025-07-24 15:47:00"),
        "note": "ThingSpeak export — only 8 channels (no pressure/rain/gas)",
    },
}


TS_FMT = "%Y-%m-%d %H:%M:%S"
# What the browser forecasters need (see onnxMlService.ts): the targets in
# every 15-minute slot of the 24-hour window, where gaps of up to two slots
# are bridged, and the other inputs only over the final hour.
TARGET_CHANNELS = ("air_temp_c", "humidity_percent")
INPUT_CHANNELS = ("water_soil_temp_c", "air_pressure_hpa",
                  "soil_moisture_raw", "light_level_raw")


def _pick_aligned_window(rows, hours, now, preferred_end):
    """Choose a recorded window that ends at the same clock time as `now` and
    has the data the forecasters need, so that shifting it by whole days keeps
    each reading at its true time of day (the forecasters use the hour of day
    as an input). Returns (rows, shift) or None."""
    from datetime import timedelta

    parsed = []
    for r in rows:
        try:
            parsed.append((datetime.strptime(r["timestamp"], TS_FMT), r))
        except (KeyError, TypeError, ValueError):
            continue
    if not parsed:
        return None
    parsed.sort(key=lambda p: p[0])

    def slots_with(chosen, channel):
        out = set()
        for ts, r in chosen:
            try:
                v = float(r[channel])
            except (KeyError, TypeError, ValueError):
                continue
            if v == v:  # not NaN
                out.add(int(ts.timestamp() // 900))
        return out

    def usable(chosen, window):
        for c in TARGET_CHANNELS:
            have, run = slots_with(chosen, c), 0
            if window[0] not in have:
                return False
            for s in window:
                run = 0 if s in have else run + 1
                if run > 2:
                    return False
        return all(all(s in slots_with(chosen, c) for s in window[-4:])
                   for c in INPUT_CHANNELS)

    n_slots = int(hours * 4)
    pref = datetime.strptime(preferred_end, TS_FMT)
    candidates = []
    day = parsed[0][0].date()
    while day <= parsed[-1][0].date():
        end = datetime.combine(day, now.time()).replace(microsecond=0)
        start = end - timedelta(hours=hours, minutes=15)
        chosen = [(ts, r) for ts, r in parsed if start < ts <= end]
        if chosen:
            last = int(max(ts for ts, _ in chosen).timestamp() // 900)
            if usable(chosen, list(range(last - n_slots + 1, last + 1))):
                candidates.append((abs((end - pref).total_seconds()), end, chosen))
        day += timedelta(days=1)
    if not candidates:
        return None
    _, end, chosen = min(candidates, key=lambda c: c[0])
    return [r for _, r in chosen], timedelta(days=(now.date() - end.date()).days)


def backfill_from_field_data(hours=24, step_minutes=5, dry_run=True,
                             source="thingspeak", align=True):
    """Replay REAL recorded field data so the newest reading lands near 'now'.

    The ONNX microclimate forecasters need an uninterrupted 24-hour history
    before they can produce a forecast; live simulation would take 24 real
    hours to build that up. This replays a real recorded window instead of
    random values, so the diurnal cycle the models were trained on is
    genuinely present.

    With align=True (default) the window is chosen to end at the current
    clock time and is shifted by whole days, so every reading keeps its real
    time of day and spacing. align=False restores the old behaviour (fixed
    window re-spaced to end at 'now'), which shifts the time of day.

    The payload carries `data_source: 'backfill_simulation'`, but the ingest
    Cloud Function stores only the sensor fields, so replayed rows are
    identified by the time range printed below.
    """
    import csv as _csv
    from datetime import timedelta

    cfg = BACKFILL_SOURCES.get(source)
    if cfg is None:
        print(f"✗ Unknown source '{source}'. "
              f"Choose from: {', '.join(BACKFILL_SOURCES)}")
        return

    here = os.path.dirname(os.path.abspath(__file__))
    source_csv = os.path.join(here, *cfg["path"])
    if not os.path.exists(source_csv):
        print(f"✗ Source data not found: {source_csv}")
        if source == "thingspeak":
            print("   Run thingspeak/map_thingspeak_fields.py first, or use "
                  "--source pi")
        return

    print(f"Source: {source} — {cfg['note']}")
    with open(source_csv, newline="") as fh:
        rows = list(_csv.DictReader(fh))

    needed = int((hours * 60) / step_minutes)
    now = datetime.now()
    shift = None
    if cfg["window"] and align:
        picked = _pick_aligned_window(rows, hours, now, cfg["window"][1])
        if picked:
            rows, shift = picked
        else:
            print("⚠️  No complete recorded window ends at this clock time; "
                  "using the fixed window (the time of day will shift).")
    if shift is None:
        if cfg["window"]:
            lo, hi = cfg["window"]
            rows = [r for r in rows if lo <= r["timestamp"] <= hi][:needed]
        else:
            rows = rows[-needed:]
        if len(rows) < needed:
            print(f"⚠️  Only {len(rows)} rows available (wanted {needed})")

    n = len(rows)
    numeric = [
        "air_temp_c", "humidity_percent", "water_soil_temp_c",
        "air_pressure_hpa", "soil_moisture_raw", "light_level_raw",
        "rain_level_raw", "co2_ppm", "nh3_ppm", "voc_ppm",
        "nitrogen_mg_kg", "phosphorus_mg_kg", "potassium_mg_kg",
    ]

    absent = [c for c in numeric if rows and c not in rows[0]]
    if absent:
        print(f"⚠️  This source has no {', '.join(absent)} channel(s); those "
              f"fields will be absent from the uploaded readings.")

    print(f"\n{'DRY RUN: ' if dry_run else ''}Backfilling {n} readings "
          f"({hours} h) for crop '{CROP_ID}'")
    if shift is not None:
        first = datetime.strptime(rows[0]["timestamp"], TS_FMT)
        last = datetime.strptime(rows[-1]["timestamp"], TS_FMT)
        print(f"Recorded window: {first} -> {last}")
        print(f"Replayed as:     {first + shift} -> {last + shift} "
              f"(shifted {shift.days} days; clock times unchanged)\n")
    else:
        print(f"Window: {now - timedelta(minutes=step_minutes * (n - 1))} -> {now}\n")

    sent = skipped = failed = 0
    for i, row in enumerate(rows):
        if shift is not None:
            ts = datetime.strptime(row["timestamp"], TS_FMT) + shift
        else:
            ts = now - timedelta(minutes=step_minutes * (n - 1 - i))
        payload = {"timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                   "crop_id": CROP_ID,
                   "data_source": "backfill_simulation"}
        # Keep every 5-minute slot so the replayed series stays evenly
        # spaced; drop only the individual fields that are missing (real
        # sensor dropouts), which the client bridges like any short gap.
        dropped = 0
        for key, value in row.items():
            if key in ("timestamp", "crop_id", "entry_id"):
                continue
            if key in numeric:
                try:
                    payload[key] = float(value)
                except (TypeError, ValueError):
                    dropped += 1
            else:
                payload[key] = value
        if dropped:
            skipped += 1

        if dry_run:
            sent += 1
            continue

        # Retry transient failures rather than abandoning the whole backfill;
        # only give up on a reading after three attempts.
        for attempt in range(3):
            if send_to_cloud_function(payload):
                sent += 1
                break
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
        else:
            failed += 1
            print(f"  reading {i + 1}/{n} failed after 3 attempts")
            if failed >= 10:
                print("✗ Too many consecutive failures; stopping.")
                break

        if (i + 1) % 25 == 0:
            print(f"  ... {i + 1}/{n} processed ({sent} sent)")

    print(f"\n{'Would send' if dry_run else 'Sent'}: {sent} readings"
          f"{f' ({skipped} had one or more sensor dropouts)' if skipped else ''}")
    if dry_run:
        print("Re-run with --execute to actually upload.")


def main():
    """Main simulation loop"""
    import argparse
    parser = argparse.ArgumentParser(
        description="Simulate the Raspberry Pi sensor node.")
    parser.add_argument("--backfill", action="store_true",
                        help="upload 24 h of real recorded field data with "
                             "shifted timestamps (needed before the ONNX "
                             "forecasters can run), then exit")
    parser.add_argument("--hours", type=float, default=24,
                        help="hours of history to backfill (default 24)")
    parser.add_argument("--source", default="pi",
                        choices=sorted(BACKFILL_SOURCES),
                        help="which recorded dataset to replay (default 'pi': "
                             "all 13 channels with clean gas and real NPK)")
    parser.add_argument("--execute", action="store_true",
                        help="actually write to Firestore (default is a dry run)")
    parser.add_argument("--no-align", action="store_true",
                        help="replay the fixed window re-spaced to end at 'now' "
                             "(old behaviour; shifts the time of day)")
    args = parser.parse_args()

    print("=" * 60)
    print("Smart Agriculture Sensor Simulator (Cloud Functions)")
    print("=" * 60)
    print(f"Pi ID: {PI_ID}")
    print(f"Data Interval: {DATA_INTERVAL_SECONDS} seconds ({DATA_INTERVAL_SECONDS/60:.1f} minutes)")
    print(f"Cloud Function URL: {CLOUD_FUNCTION_INGEST_URL}")
    print("=" * 60)
    
    # Fetch active crop profile ID from Cloud Function
    print("\n📡 Fetching active crop profile from Cloud Function...")
    active_crop_id = get_pi_config()
    
    if active_crop_id:
        print(f"✓ Using crop profile: {active_crop_id}")
        # Override CROP_ID with the one from Cloud Function
        global CROP_ID
        CROP_ID = active_crop_id
    else:
        print(f"⚠️  Failed to fetch crop profile. Using default: {CROP_ID}")

    if args.backfill:
        backfill_from_field_data(hours=args.hours, dry_run=not args.execute,
                                 source=args.source, align=not args.no_align)
        return

    # Initialize simulator
    simulator = SensorSimulator()
    
    print("\n🚀 Starting sensor simulation...")
    print("📊 Data will be sent via Cloud Function to Firestore")
    print("⏱️  Press Ctrl+C to stop the simulation\n")
    
    try:
        # Send initial data immediately
        print("📡 Collecting initial sensor readings...")
        sensor_data = simulator.generate_sensor_data()
        simulator.print_sensor_data(sensor_data)
        send_to_cloud_function(sensor_data)
        
        print(f"\n✓ Initial data sent. Next reading in {DATA_INTERVAL_SECONDS/60:.1f} minutes...")
        
        # Continue with regular intervals
        while True:
            time.sleep(DATA_INTERVAL_SECONDS)
            
            print(f"\n📡 Collecting sensor readings...")
            sensor_data = simulator.generate_sensor_data()
            simulator.print_sensor_data(sensor_data)
            send_to_cloud_function(sensor_data)
            
            print(f"\n✓ Data sent. Next reading in {DATA_INTERVAL_SECONDS/60:.1f} minutes...")
    
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("🛑 Simulation stopped by user")
        print("=" * 60)
        print("Thank you for using the Smart Agriculture Sensor Simulator!")
    
    except Exception as e:
        print(f"\n\n✗ Unexpected error: {e}")
        print("Simulation terminated.")


if __name__ == "__main__":
    main()
