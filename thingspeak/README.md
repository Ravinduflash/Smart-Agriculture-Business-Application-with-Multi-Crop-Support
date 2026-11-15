# ThingSpeak channel export

Channel **2989974** was the original cloud sink before the migration to
Firebase. Field numbers carry no names in the export, so `map_thingspeak_fields.py`
applies the mapping recorded in `data.txt`:

| Field | Column | Sensor |
|---|---|---|
| field1 | `air_temp_c` | DHT22 |
| field2 | `humidity_percent` | DHT22 |
| field3 | `water_soil_temp_c` | DS18B20 |
| field4 | `soil_moisture_raw` | HW-080 |
| field5 | `light_level_raw` | LDR |
| field6 | `nitrogen_mg_kg` | NPK (RS-485) |
| field7 | `phosphorus_mg_kg` | NPK (RS-485) |
| field8 | `potassium_mg_kg` | NPK (RS-485) |

## Usage

```bash
python map_thingspeak_fields.py                      # feeds (3).csv -> thingspeak_mapped.csv
python map_thingspeak_fields.py --infile other.csv --outfile out.csv
```

Output: 18,396 readings, 19 Jun – 18 Sep 2025, with status columns derived
using the same thresholds as `raspberry_module/all_sensors_script_new.py`.

## Two corrections the script applies

**Timezone.** ThingSpeak stores `created_at` in UTC; the Pi logs local time
(UTC+5:30), so timestamps are converted via `Asia/Colombo`. Without this the
two sources are misaligned by 5.5 h — which decorrelates the diurnal channels
completely while leaving slow-moving ones (soil moisture, NPK) looking fine,
so the error is easy to miss. Verified: after conversion all eight channels
correlate at r = 1.000 against `amaranthus_dataset_1_aligned.csv`.

**Fault codes.** `32767` (int16 saturation) in the soil-moisture and light
channels, and negative LDR counts, are masked to missing rather than treated
as measurements.

## Relationship to the Pi's local logs

ThingSpeak's free tier caps a channel at 8 fields, so the node uploaded only
these eight and kept the **full** record (air pressure, rain, CO2, NH3, VOC)
in its local CSVs. This export is therefore a *subset mirror*, not a separate
record: across the 8,227 overlapping readings the nitrogen values are
identical in all 8,227, with no case where the Pi logged 0 and ThingSpeak held
a real value. The Pi logs are the authoritative source and contain more
non-zero NPK (5,480 vs 5,071) because they run to 11 Oct while this export
stops on 18 Sep.

NPK coverage in this export:

| Nutrient | Non-zero readings | Max |
|---|---|---|
| Nitrogen | 5,071 / 18,396 (27.6%) | 299 mg/kg |
| Phosphorus | 13,580 / 18,396 (73.8%) | 734 mg/kg |
| Potassium | 12,268 / 18,396 (66.7%) | 723 mg/kg |

## Use with the simulator

`sensor_simulator.py --backfill` defaults to `--source thingspeak`, replaying
the 23–24 July window (100% NPK coverage, full diurnal temperature swing).
Use `--source pi` to replay the Pi log tail instead — note its final October
window has all-zero NPK, which surfaces as a nutrient-deficiency alert on the
dashboard.

**Caveat:** because of the 8-field limit, replaying this source leaves air
pressure, rain, and the three gas channels absent from the uploaded readings.
The simulator prints a warning listing them.

## Credentials

`data.txt` in this folder has the API keys redacted. The copy under
`SAS Backup/` still contains live Write/Read keys — those should be
regenerated in ThingSpeak if the project was ever shared or pushed publicly.
