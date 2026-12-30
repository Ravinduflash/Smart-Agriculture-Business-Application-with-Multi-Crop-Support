# Smart Agriculture System with Multi-Crop Support

A low-cost sensor node sends readings from a vegetable field to a web app every 5 minutes. The app shows them in English, Sinhala and Tamil, forecasts temperature and humidity, and checks the sensors for faults.

We built it for small vegetable farmers in Sri Lanka. It started as our final-year project in Business Analytics at the University of Moratuwa, and we tested it in the field from June to October 2025.

<p>
  <img src="ml_pipeline/figures/col/photo_node.jpg" width="32%" alt="The open sensor node on a board between Amaranthus plants">
  <img src="ml_pipeline/figures/col/photo_field_work.jpg" width="32%" alt="The sensor node under a blue plastic basin with a glass sheet on top, while a team member prepares the soil by hand">
  <img src="ml_pipeline/figures/col/photo_plot.jpg" width="32%" alt="The Amaranthus test plot with the sensor node at its edge">
</p>

*Left: the open sensor node. Middle: the node under its cover while we prepare the soil. Right: our Amaranthus test plot in Payagala, Sri Lanka.*

## Paper

G. M. R. Dulshan, H. O. N. P. Gunarathna, S. G. S. Hewawalpita and S. H. N. P. De Silva, "Smart Agriculture System with Multi-Crop Support: IoT-Based Monitoring and ML/AI Integration", 10th SLAAI International Conference on Artificial Intelligence (SLAAI-ICAI 2026), Sri Lanka. Presented on 20 November 2026, publication pending.

## How it works

```mermaid
flowchart LR
    node["Sensor node<br/>Raspberry Pi 4B"] -->|Wi-Fi| cloud["Cloud<br/>Google Firebase"]
    cloud --> app["Web app<br/>React and TypeScript"]
    app --> models["Forecasts and fault check<br/>in the browser (ONNX)"]
    models --> gemini["Google Gemini<br/>explains the results"]
```

- **Sensor node:** a Raspberry Pi 4B reads the sensors, saves every reading to a CSV file and sends it over Wi-Fi. The sensors cost about LKR 12,500, without the Raspberry Pi.
- **Cloud:** a Cloud Function stores the readings in Google Firestore. During the field tests in 2025 we used ThingSpeak instead.
- **Web app:** the forecasting and fault-detection models are small (about 14 kB in total) and run in the browser, so the predictions need no server. Google Gemini explains the results in simple words, but it does not make the forecasts. The crop, planting and harvest advice comes from fixed rules based on published farming guides.

| Sensor | What it measures |
|---|---|
| DHT22 | Air temperature and humidity |
| DS18B20 | Soil temperature |
| HW-080 | Soil moisture |
| NPK probe (RS-485) | Nitrogen, phosphorus and potassium in the soil |
| BMP180 | Air pressure |
| LDR | Light |
| Rain sensor | Rain |
| MQ135 | Gas (estimates of CO₂, NH₃ and VOC) |

## Results

We collected 23,166 readings in five field deployments. For testing, we kept the last 20% of each deployment, with a gap of 48 hours before it.

| Task | Result |
|---|---|
| Temperature, 1 hour ahead | Average error 1.53 °C, 16% lower than the best simple forecast |
| Humidity, 1 hour ahead | Average error 3.76 percentage points, 28% lower than the best simple forecast |
| Temperature and humidity, 6 and 24 hours ahead | No clear gain over "the same as yesterday at this time" |
| Faulty gas sensor | Two detectors found 100% of the wrong readings, with 0.3% and 1.7% false alarms on a later deployment |

Only the gain for humidity is statistically significant. The forecasting model is a small ridge regression. Within the same deployments, it matched or beat an untuned LSTM network. The 1.7% is from an autoencoder and depends on the random seed used in training: with 30 other seeds, the median was about 6%.

All methods, tables and corrections are in [`ml_pipeline/RESULTS.md`](ml_pipeline/RESULTS.md).

## What did not work, and known limits

- **Harvest and yield model.** We had too few real harvests, so [`CYP Model.ipynb`](CYP%20Model.ipynb) uses 200 simulated fields. Its high score (R² of 0.99) only shows that it learned our simulation, so the app does not use this model.
- **Two sensor faults.** After a loose wire was repaired on 22 June 2025, the gas sensor gave wrong values: about 50 to 100 times too high in the first week, and about 170 to 370 times too high by early August. The light sensor was stuck. Our fault detectors learned the stuck light sensor as normal, because the fault was already in the training data. In the later deployments the gas values were still too high, so we divided them by 350 before training and testing. The false-alarm results depend on this step.
- **New place, new training.** After we moved the sensor node, the 24-hour forecasts were much worse than a simple forecast. The models need new data after every move.
- **Values from inside the box.** The cover of the sensor node gets hot in the sun, so its temperature and humidity are not the same as in the open air.
- **Soil values are only trends.** We did not calibrate the soil moisture and NPK sensors in a laboratory.
- **Not tested yet.** We have only informal feedback from users, and we have not evaluated the farming advice from Google Gemini.

## What is in this repository

| Folder or file | What is inside |
|---|---|
| [`raspberry_module/`](raspberry_module) | Scripts for the Raspberry Pi, and scripts that create sample readings. [`sensor_node.md`](raspberry_module/sensor_node.md) explains the wiring and calibration. |
| [`firebase-functions-python/`](firebase-functions-python) | Cloud Functions that receive and store the readings |
| [`Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/`](Frontend/ToolTip%20-%20Netlify%20-%20copy-of-thingspeak-test-smart-agri-dashboard%20-%20Copy) | The current web app |
| [`ml_pipeline/`](ml_pipeline) | Data preparation, models, tests, tables and figures of the paper |
| [`ml_pipeline/data/master_dataset.csv`](ml_pipeline/data/master_dataset.csv) | All 23,166 readings with fault labels |
| Other CSV files | Sensor logs of the field deployments, raw and cleaned |
| Other folders | Old versions, notes and generated files. The accuracy numbers in the two old web apps are sample text, not results. |

## Try it

First, get the code:

```bash
git clone https://github.com/Ravinduflash/Smart-Agriculture-Business-Application-with-Multi-Crop-Support.git
cd Smart-Agriculture-Business-Application-with-Multi-Crop-Support
```

### See sample readings (no hardware needed)

```bash
python raspberry_module/all_sensors_script_mock.py
```

This needs only Python 3. It prints random sample readings every 15 seconds and saves them in `sensor_log_mock.csv`. Press Ctrl+C to stop it.

### Repeat the machine learning results

```bash
pip install numpy pandas matplotlib scikit-learn xgboost torch
cd ml_pipeline
python build_master_dataset.py   # joins the five deployments and labels the faults
python common_subset_eval.py     # forecasts: the main table of the paper
python anomaly_detection.py      # fault detection
```

The forecast script takes a few minutes. The ridge results repeat exactly, but the XGBoost and LSTM results can change a little with other library versions. All other scripts, for the figures, extra checks and browser models, are listed in [`RESULTS.md`](ml_pipeline/RESULTS.md).

### Run the web app

You need Node.js 20 or newer and your own Firebase project with e-mail sign-in, a Firestore database named `sasapp`, and the Cloud Functions from this repository. The explanations also need a Gemini API key.

```bash
cd "Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy"
npm install
```

Create a file named `.env.local` in this folder and fill in your own values:

```
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_FIREBASE_DATABASE_ID=sasapp
GEMINI_API_KEY=
```

Then start the app with `npm run dev`. Without the Firebase values, the page stays empty.

To send sample readings to your app, put the address of your own Cloud Function at the top of `raspberry_module/sensor_simulator.py` and run it.

### Run the sensor node

1. Connect the sensors to a Raspberry Pi as described in [`sensor_node.md`](raspberry_module/sensor_node.md). Turn on I2C, 1-Wire and the serial port with `sudo raspi-config`.
2. Put your own Cloud Function addresses and ThingSpeak key at the top of `raspberry_module/all_sensors_script_new.py`. Do not commit your keys.
3. Install the packages and start the script:

```bash
cd raspberry_module
bash setup.sh
python3 all_sensors_script_new.py
```

## Authors

We built this as students of the University of Moratuwa, Sri Lanka.

- **Ravindu Dulshan:** sensor node, web app, AI features, machine learning models, and first author of the paper
- **Oshan Niluminda:** field setup, monitoring of the plants, harvest cycles and sensor node, and project support

## License

MIT License, see [`LICENSE`](LICENSE).
