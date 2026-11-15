import firebase_admin
from firebase_admin import firestore
from firebase_functions import https_fn, options
import json
import datetime

# Initialize Firebase Admin
firebase_admin.initialize_app()

def get_db():
    return firestore.client(database_id="sasapp")


@https_fn.on_call()
def get_pi_config(req: https_fn.CallableRequest) -> dict:
    """
    Called by Raspberry Pi to get its current crop configuration.
    """
    try:
        pi_id = req.data.get("piId")
        if not pi_id:
            raise https_fn.HttpsError(
                code=https_fn.FunctionsErrorCode.INVALID_ARGUMENT,
                message="Pi ID is required"
            )

        # Read Pi configuration from Firestore
        pi_config_ref = get_db().collection("piConfigs").document(pi_id)
        pi_config_doc = pi_config_ref.get()

        if not pi_config_doc.exists:
            raise https_fn.HttpsError(
                code=https_fn.FunctionsErrorCode.NOT_FOUND,
                message=f"Pi configuration not found for ID: {pi_id}"
            )

        pi_config = pi_config_doc.to_dict()

        # If cropProfileId exists, fetch the crop profile details
        crop_profile_id = pi_config.get("cropProfileId")
        if crop_profile_id:
            crop_profile_doc = get_db().collection("cropProfiles").document(crop_profile_id).get()
            if crop_profile_doc.exists:
                pi_config["cropProfile"] = crop_profile_doc.to_dict()

        return {
            "success": True,
            "config": pi_config
        }
    except Exception as e:
        print(f"Error fetching Pi config: {e}")
        if isinstance(e, https_fn.HttpsError):
            raise e
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INTERNAL,
            message=str(e)
        )

@https_fn.on_request(cors=options.CorsOptions(cors_origins="*", cors_methods=["POST", "OPTIONS"]))
def ingest_sensor_data(req: https_fn.Request) -> https_fn.Response:
    """
    Receives sensor data from Raspberry Pi and stores it in Firestore.
    Standardizes on 'crop_id' for field naming.
    """
    # Handle preflight OPTIONS request
    if req.method == "OPTIONS":
        return https_fn.Response(status=204)

    if req.method != "POST":
        return https_fn.Response("Method not allowed. Use POST.", status=405)

    try:
        sensor_data = req.get_json()
        if not sensor_data:
             return https_fn.Response("Invalid JSON payload", status=400)

        # Validate required fields
        # Support legacy 'crop_type' but prioritize 'crop_id'
        crop_id = sensor_data.get("crop_id") or sensor_data.get("crop_type")
        timestamp = sensor_data.get("timestamp")

        if not crop_id or not timestamp:
            return https_fn.Response(
                json.dumps({"error": "Missing required fields: crop_id and timestamp"}),
                status=400,
                mimetype="application/json"
            )

        # Validate and clean sensor data
        cleaned_data = {
            "timestamp": timestamp,
            "crop_id": crop_id,
            "air_temp_c": float(sensor_data.get("air_temp_c")) if sensor_data.get("air_temp_c") is not None else None,
            "humidity_percent": float(sensor_data.get("humidity_percent")) if sensor_data.get("humidity_percent") is not None else None,
            "water_soil_temp_c": float(sensor_data.get("water_soil_temp_c")) if sensor_data.get("water_soil_temp_c") is not None else None,
            "air_pressure_hpa": float(sensor_data.get("air_pressure_hpa")) if sensor_data.get("air_pressure_hpa") is not None else None,
            "air_pressure_status": sensor_data.get("air_pressure_status"),
            "soil_moisture_raw": float(sensor_data.get("soil_moisture_raw")) if sensor_data.get("soil_moisture_raw") is not None else None,
            "soil_moisture_status": sensor_data.get("soil_moisture_status"),
            "light_level_raw": float(sensor_data.get("light_level_raw")) if sensor_data.get("light_level_raw") is not None else None,
            "light_level_status": sensor_data.get("light_level_status"),
            "rain_level_raw": float(sensor_data.get("rain_level_raw")) if sensor_data.get("rain_level_raw") is not None else None,
            "rain_level_status": sensor_data.get("rain_level_status"),
            "co2_ppm": float(sensor_data.get("co2_ppm")) if sensor_data.get("co2_ppm") is not None else None,
            "nh3_ppm": float(sensor_data.get("nh3_ppm")) if sensor_data.get("nh3_ppm") is not None else None,
            "voc_ppm": float(sensor_data.get("voc_ppm")) if sensor_data.get("voc_ppm") is not None else None,
            "nitrogen_mg_kg": float(sensor_data.get("nitrogen_mg_kg")) if sensor_data.get("nitrogen_mg_kg") is not None else None,
            "nitrogen_status": sensor_data.get("nitrogen_status"),
            "phosphorus_mg_kg": float(sensor_data.get("phosphorus_mg_kg")) if sensor_data.get("phosphorus_mg_kg") is not None else None,
            "phosphorus_status": sensor_data.get("phosphorus_status"),
            "potassium_mg_kg": float(sensor_data.get("potassium_mg_kg")) if sensor_data.get("potassium_mg_kg") is not None else None,
            "potassium_status": sensor_data.get("potassium_status"),
            "uploaded_at": firestore.SERVER_TIMESTAMP
        }

        # Generate deterministic document ID from timestamp and crop ID
        # Format: cropId_YYYY_MM_DD_HH_MM_SS
        timestamp_slug = timestamp.replace(":", "_").replace("-", "_").replace(" ", "_")
        doc_id = f"{crop_id}_{timestamp_slug}"

        # Write to Firestore
        get_db().collection("sensorReadings").document(doc_id).set(cleaned_data)

        print(f"Sensor data ingested successfully: {doc_id}")
        return https_fn.Response(
            json.dumps({
                "success": True,
                "message": "Sensor data stored successfully",
                "documentId": doc_id
            }),
            status=200,
            mimetype="application/json"
        )

    except Exception as e:
        print(f"Error ingesting sensor data: {e}")
        return https_fn.Response(
            json.dumps({"error": "Internal server error", "message": str(e)}),
            status=500,
            mimetype="application/json"
        )

@https_fn.on_call()
def get_latest_sensor_readings(req: https_fn.CallableRequest) -> dict:
    """
    Returns latest sensor readings for a specific crop.
    """
    try:
        crop_id = req.data.get("crop_id") or req.data.get("cropType")
        limit = req.data.get("limit", 10)

        query = get_db().collection("sensorReadings").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(limit)

        if crop_id:
            query = query.where("crop_id", "==", crop_id)

        snapshot = query.get()
        readings = []
        for doc in snapshot:
            data = doc.to_dict()
            # Convert timestamp to string for JSON serialization if necessary
            if "uploaded_at" in data and data["uploaded_at"]:
                data["uploaded_at"] = data["uploaded_at"].isoformat()
            readings.append({"id": doc.id, **data})

        return {
            "success": True,
            "readings": readings,
            "count": len(readings)
        }
    except Exception as e:
        print(f"Error fetching sensor readings: {e}")
        raise https_fn.HttpsError(
            code=https_fn.FunctionsErrorCode.INTERNAL,
            message=str(e)
        )
