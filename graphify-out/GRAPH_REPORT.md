# Graph Report - Smart-Agriculture-Business-Application-with-Multi-Crop-Support  (2026-12-30)

## Corpus Check
- 214 files · ~325,845 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 951 nodes · 1325 edges · 68 communities detected
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 40 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c8087562`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]
- [[_COMMUNITY_Community 35|Community 35]]
- [[_COMMUNITY_Community 36|Community 36]]
- [[_COMMUNITY_Community 37|Community 37]]
- [[_COMMUNITY_Community 38|Community 38]]
- [[_COMMUNITY_Community 39|Community 39]]
- [[_COMMUNITY_Community 40|Community 40]]
- [[_COMMUNITY_Community 41|Community 41]]
- [[_COMMUNITY_Community 42|Community 42]]
- [[_COMMUNITY_Community 44|Community 44]]
- [[_COMMUNITY_Community 45|Community 45]]
- [[_COMMUNITY_Community 46|Community 46]]
- [[_COMMUNITY_Community 47|Community 47]]
- [[_COMMUNITY_Community 48|Community 48]]
- [[_COMMUNITY_Community 49|Community 49]]
- [[_COMMUNITY_Community 50|Community 50]]
- [[_COMMUNITY_Community 51|Community 51]]
- [[_COMMUNITY_Community 54|Community 54]]
- [[_COMMUNITY_Community 59|Community 59]]
- [[_COMMUNITY_Community 60|Community 60]]
- [[_COMMUNITY_Community 61|Community 61]]
- [[_COMMUNITY_Community 62|Community 62]]
- [[_COMMUNITY_Community 63|Community 63]]
- [[_COMMUNITY_Community 67|Community 67]]
- [[_COMMUNITY_Community 69|Community 69]]
- [[_COMMUNITY_Community 70|Community 70]]
- [[_COMMUNITY_Community 71|Community 71]]
- [[_COMMUNITY_Community 72|Community 72]]
- [[_COMMUNITY_Community 76|Community 76]]
- [[_COMMUNITY_Community 79|Community 79]]
- [[_COMMUNITY_Community 86|Community 86]]
- [[_COMMUNITY_Community 87|Community 87]]
- [[_COMMUNITY_Community 88|Community 88]]
- [[_COMMUNITY_Community 94|Community 94]]

## God Nodes (most connected - your core abstractions)
1. `FirestoreService` - 53 edges
2. `NotificationService` - 26 edges
3. `SmartAgriculturePiClient` - 12 edges
4. `getDetailedErrorMessage()` - 11 edges
5. `AuthService` - 11 edges
6. `getLanguageInstruction()` - 10 edges
7. `getCropOptimalConditions()` - 10 edges
8. `getAICropRecommendations()` - 10 edges
9. `generateTextWithFallback()` - 10 edges
10. `runOnnxInsights()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `testGeminiIntegration()` --calls--> `processSmartFarmingQuery()`  [INFERRED]
  Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/test-ai-integration.js → Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/services/helpContentService.ts
- `handleRun()` --calls--> `runOnnxInsights()`  [INFERRED]
  Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/components/OnnxInsightsPanel.tsx → Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/services/onnxMlService.ts
- `loadOnnxInsights()` --calls--> `runOnnxInsights()`  [INFERRED]
  Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/pages/DashboardPage.tsx → Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/services/onnxMlService.ts
- `handleTrainDiseaseModel()` --calls--> `analyzePlantDisease()`  [INFERRED]
  Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/pages/MLModelsPage.tsx → Frontend/ToolTip - Netlify - copy-of-thingspeak-test-smart-agri-dashboard - Copy/services/geminiService.ts
- `export_forecasters()` --calls--> `load_grid()`  [INFERRED]
  ml_pipeline/export_onnx.py → ml_pipeline/forecasting.py

## Communities (126 total, 23 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.06
Nodes (36): formattedDateTime(), getPageTitle(), handleLanguageChange(), handleNotificationClick(), NotificationItem(), NavItem(), changeLanguage(), fetchTranslations() (+28 more)

### Community 1 - "Community 1"
Cohesion: 0.08
Nodes (26): fetchAdvice(), getCardUnit(), getCardValue(), getStatusTextColorClass(), getTranslatedStatus(), handleSeeMoreClick(), getSensorIcon(), getStatusTextColorClass() (+18 more)

### Community 2 - "Community 2"
Cohesion: 0.09
Nodes (29): handleRun(), handleKeyPress(), handleQuestionClick(), handleSubmit(), sendMessage(), useHelpMode(), useHelpableElement(), loadLiveData() (+21 more)

### Community 3 - "Community 3"
Cohesion: 0.07
Nodes (23): handleAddCrop(), openModal(), resetModalState(), IconAnalytics(), IconChartBar(), IconChevronDown(), IconChip(), IconCrop() (+15 more)

### Community 4 - "Community 4"
Cohesion: 0.06
Nodes (38): backfill_from_field_data(), generate_realistic_value(), get_air_pressure_status(), get_light_level_status(), get_npk_status(), get_pi_config(), get_rain_level_status(), get_soil_moisture_status() (+30 more)

### Community 6 - "Community 6"
Cohesion: 0.08
Nodes (27): calculate_crc(), calculate_true_values(), fetch_pi_config(), log_to_csv(), main(), Fetches the latest configuration from Cloud Functions., Sends collected sensor data to the Firestore database., Sends collected sensor data to the ingestion Cloud Function. (+19 more)

### Community 7 - "Community 7"
Cohesion: 0.1
Nodes (27): day_block_ci(), main(), Like-for-like forecasting comparison for the camera-ready paper.  The original t, 95% CI of MAE(a) - MAE(b), resampling whole test days., tabular_models(), build_supervised(), evaluate(), load_grid() (+19 more)

### Community 8 - "Community 8"
Cohesion: 0.09
Nodes (20): Raspberry Pi Firestore Client for Smart Agriculture System Sends sensor data to, Listen for real-time configuration changes from Firestore                  Arg, Read sensor data from Raspberry Pi sensors         Integrates with your existin, Generate mock sensor readings for testing, Calculate status strings from raw sensor readings                  Args:, Generate mock sensor readings for testing, Calculate status strings from raw sensor readings                  Args:, Sends sensor data to the ingestion Cloud Function                  Args: (+12 more)

### Community 10 - "Community 10"
Cohesion: 0.11
Nodes (18): calculate_crc(), calculate_true_values(), log_to_csv(), main(), Appends a row of sensor data to the specified CSV file., # IMPORTANT: Find this value by running the sensor in fresh, clean outdoor air f, # NOTE: This value is unusually high. Please double-check that the sensor was fu, read_bmp180() (+10 more)

### Community 11 - "Community 11"
Cohesion: 0.14
Nodes (21): get_mock_air_pressure(), get_mock_air_temp(), get_mock_gas_ppm(), get_mock_humidity(), get_mock_ldr(), get_mock_npk(), get_mock_rain(), get_mock_soil_moisture() (+13 more)

### Community 12 - "Community 12"
Cohesion: 0.15
Nodes (12): clearChat(), getWelcomeMessage(), handleQuickAction(), handleSendMessage(), getRelatedTopics(), searchKnowledgeBase(), generateAIHelpResponse(), getContextualPrompt() (+4 more)

### Community 13 - "Community 13"
Cohesion: 0.13
Nodes (6): AuthService, runAuthTests(), testGetUserProfile(), testSignIn(), testSignUp(), testUpdateUserCrop()

### Community 14 - "Community 14"
Cohesion: 0.16
Nodes (20): add_after(), anchor_to_inline(), delete(), find(), insert_ordered(), italicize_sci_names(), Turn the floating (anchored) picture in p into an inline picture and     return, Insert el into parent before the first child that the OOXML schema     places af (+12 more)

### Community 15 - "Community 15"
Cohesion: 0.12
Nodes (5): SmartTooltip(), getTooltipContent(), useTooltip(), useTooltipManager(), TooltipManager

### Community 16 - "Community 16"
Cohesion: 0.21
Nodes (11): AE, ae_scores(), fit_ae(), load(), main(), Sensor-fault / anomaly detection experiment for the SAS paper.  Setup:   * Detec, standardize(), export_autoencoder() (+3 more)

### Community 17 - "Community 17"
Cohesion: 0.26
Nodes (10): fetchFirestoreHistoricalData(), getDefaultStatus(), getHumidityStatus(), getNPKStatus(), getSoilTemperatureStatus(), getTemperatureStatus(), mapFirestoreToCompositeHistoricalData(), mapFirestoreToHistoricalData() (+2 more)

### Community 18 - "Community 18"
Cohesion: 0.3
Nodes (10): loadOnnxInsights(), buildFeatures(), buildGrid(), getSession(), getSpec(), isUsable(), parseTs(), runFaultDetector() (+2 more)

### Community 19 - "Community 19"
Cohesion: 0.18
Nodes (8): FirestoreDataUploader, Complete Guide: Upload Historical CSV Data to Cloud Firestore Author: Smart Agr, Handles uploading historical CSV data directly into Cloud Firestore, Handles uploading historical CSV data directly into Cloud Firestore, Initialize Firebase Firestore connection, Initialize Firebase Firestore connection, Upload CSV data to Firestore using batched writes.         Firestore supports a, Upload CSV data to Firestore using batched writes.         Firestore supports a

### Community 20 - "Community 20"
Cohesion: 0.25
Nodes (10): calculate_concentration(), calculate_resistance(), interpret_agriculture_impact(), main(), Convert voltage to sensor resistance (Rs)., Convert resistance ratio to gas concentration in ppm., Interpret gas concentration for agricultural impact., Recommend suitable crops based on gas levels. (+2 more)

### Community 21 - "Community 21"
Cohesion: 0.4
Nodes (6): handleRun(), getCrop(), channelMean(), estimateHarvest(), plantingWindow(), recommendCrops()

### Community 22 - "Community 22"
Cohesion: 0.33
Nodes (9): calculate_altitude(), calculate_true_values(), Calculate altitude based on the pressure reading.     :param pressure: Measured, read_calibration_data(), read_raw_pressure(), read_raw_temp(), read_sensor(), read_signed_16bit() (+1 more)

### Community 23 - "Community 23"
Cohesion: 0.22
Nodes (8): calculate_concentration(), calculate_resistance(), interpret_agriculture_impact(), Convert voltage to sensor resistance (Rs)., Convert resistance ratio to gas concentration in ppm., Interpret gas concentration for agricultural impact., Recommend suitable crops based on gas levels., recommend_crops()

### Community 24 - "Community 24"
Cohesion: 0.25
Nodes (7): initialize_pi_config(), Initialize Raspberry Pi Configuration in Firestore Creates the piConfigs docume, Test retrieving the configuration (simulates what the Cloud Function does), Create or update Pi configuration in Firestore, Check if the amaranthus crop profile exists, test_get_config(), verify_crop_profile_exists()

### Community 25 - "Community 25"
Cohesion: 0.36
Nodes (7): check_package(), check_python_version(), install_package(), main(), Check if Python version is compatible., Install a package using pip., Check if a package is installed.

### Community 26 - "Community 26"
Cohesion: 0.36
Nodes (4): main(), Smart Agriculture System: Idempotent CSV Uploader This script prevents duplicat, Generates a deterministic ID: hash(timestamp + crop_id), SmartFirestoreUploader

### Community 27 - "Community 27"
Cohesion: 0.43
Nodes (6): delete_all_sensor_readings(), main(), Delete all sensor readings from Firestore and re-upload with correct column mapp, Delete all documents from sensorReadings collection, Upload sensor data with CORRECT column mapping, upload_corrected_data()

### Community 28 - "Community 28"
Cohesion: 0.43
Nodes (6): parse_float(), parse_string(), Upload Amaranthus data with proper CSV parsing Skips the malformed first row an, Safely parse float value, Safely parse string value, upload_correct_data()

### Community 29 - "Community 29"
Cohesion: 0.43
Nodes (6): Upload Amaranthus CSV to Firestore with CORRECT column mapping Based on all_sen, Convert to float, handling N/A and invalid values, Convert to string, handling N/A and invalid values, safe_float(), safe_string(), upload_amaranthus_data()

### Community 30 - "Community 30"
Cohesion: 0.36
Nodes (7): get_db(), get_latest_sensor_readings(), get_pi_config(), ingest_sensor_data(), Returns latest sensor readings for a specific crop., Called by Raspberry Pi to get its current crop configuration., Receives sensor data from Raspberry Pi and stores it in Firestore.     Standardi

### Community 31 - "Community 31"
Cohesion: 0.32
Nodes (4): useNavigation(), useCustomNavigate(), debugNavigation(), forceNavigationRefresh()

### Community 33 - "Community 33"
Cohesion: 0.32
Nodes (7): get_active_crop_id(), get_pi_config(), Raspberry Pi Config Fetcher Calls Firebase Cloud Function to get the current cr, Test the Cloud Function connection, Call the getPiConfig Cloud Function to get current crop configuration, Get just the active crop ID (simplified version)          Returns:         st, test_connection()

### Community 34 - "Community 34"
Cohesion: 0.57
Nodes (5): locate_service_account(), main(), parse_float_safe(), Upload a single CSV file and return (uploaded, skipped) counts., upload_csv_file()

### Community 35 - "Community 35"
Cohesion: 0.43
Nodes (5): parse_value(), Upload Amaranthus Sensor Data CSV to Firestore (Fixed Column Mapping) Handles m, Parse value handling N/A and converting to appropriate type, Upload sensor data from CSV to Firestore with correct column mapping, upload_sensor_data_to_firestore()

### Community 36 - "Community 36"
Cohesion: 0.43
Nodes (5): parse_value(), Upload Amaranthus Sensor Data CSV to Firestore Fixed version that handles the a, Parse value handling N/A and converting to appropriate type, Upload sensor data from CSV to Firestore, upload_sensor_data_to_firestore()

### Community 37 - "Community 37"
Cohesion: 0.43
Nodes (5): parse_value(), Upload Amaranthus Sensor Data CSV to Firestore Uploads historical sensor readin, Parse value handling N/A and converting to appropriate type, Upload sensor data from CSV to Firestore, upload_sensor_data_to_firestore()

### Community 38 - "Community 38"
Cohesion: 0.33
Nodes (6): find_working_sensor(), interpret_temperature(), Find the first working DS18B20 sensor, Interpret temperature based on thresholds., Read temperature from DS18B20 using the Linux 1-Wire interface., read_temperature()

### Community 39 - "Community 39"
Cohesion: 0.4
Nodes (3): ProtectedRoute(), AuthProvider(), useAuth()

### Community 40 - "Community 40"
Cohesion: 0.6
Nodes (5): find(), H <- old G(interim AI), I <- old H(impact); new G keeps its letter., relabel(), set_text(), trim_submission()

### Community 41 - "Community 41"
Cohesion: 0.47
Nodes (4): delete(), delete_between(), find(), Delete paragraphs from the one containing start_sub (inclusive) up to     the on

### Community 42 - "Community 42"
Cohesion: 0.8
Nodes (3): locate_service_account(), main(), parse_float_safe()

### Community 44 - "Community 44"
Cohesion: 0.4
Nodes (4): interpret_temperature(), Simulate DS18B20 temperature reading for testing purposes., Interpret temperature based on thresholds., read_temperature()

### Community 45 - "Community 45"
Cohesion: 0.6
Nodes (4): calculate_crc(), get_nutrient_status(), main(), Get nutrient status based on value

### Community 47 - "Community 47"
Cohesion: 0.67
Nodes (3): main(), Return a row with values aligned to EXPECTED_COLUMNS.      The source rows con, realign_row()

### Community 54 - "Community 54"
Cohesion: 0.67
Nodes (3): load_one(), main(), Merge all Amaranthus Pi sensor CSVs into one master dataset.  Outputs (in ml_pip

### Community 59 - "Community 59"
Cohesion: 0.5
Nodes (3): Setup Script: Create piConfigs Collection in Firestore ========================, Create piConfigs document in Firestore, setup_pi_config()

## Knowledge Gaps
- **146 isolated node(s):** `comprehensive_test.py`, `CSV Structure Diagnostic - Find out why uploads are failing`, `Complete Guide: Upload Historical CSV Data to Cloud Firestore Author: Smart Agr`, `Handles uploading historical CSV data directly into Cloud Firestore`, `Initialize Firebase Firestore connection` (+141 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `FirestoreService` connect `Community 5` to `Community 0`, `Community 1`, `Community 65`, `Community 3`, `Community 39`, `Community 13`, `Community 17`, `Community 18`, `Community 53`, `Community 21`, `Community 85`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **Why does `NotificationService` connect `Community 9` to `Community 1`, `Community 3`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Why does `useTooltip()` connect `Community 15` to `Community 1`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **What connects `comprehensive_test.py`, `CSV Structure Diagnostic - Find out why uploads are failing`, `Complete Guide: Upload Historical CSV Data to Cloud Firestore Author: Smart Agr` to the rest of the system?**
  _146 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.06 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.09 - nodes in this community are weakly interconnected._