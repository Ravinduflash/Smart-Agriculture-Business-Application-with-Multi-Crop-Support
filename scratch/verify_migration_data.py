import firebase_admin
from firebase_admin import credentials, firestore
import os

def verify_sas_migration():
    print("=" * 60)
    print("SAS Migration Verification - Project: gen-lang-client-0092156800")
    print("=" * 60)
    
    # Path to service account key in root
    key_path = "serviceAccountKey.json"
    
    if not os.path.exists(key_path):
        print(f"ERROR: {key_path} not found in root directory.")
        return

    try:
        # Initialize Firebase Admin SDK
        cred = credentials.Certificate(key_path)
        # Check if already initialized to avoid error
        if not firebase_admin._apps:
            firebase_admin.initialize_app(cred)
        
        db = firestore.client(database='(default)')
        print(f"✓ Connected to Firestore project: gen-lang-client-0092156800")
        
        # 1. Check piConfigs
        print("\nChecking piConfigs collection...")
        pi_ref = db.collection('piConfigs').document('raspberry_pi_01')
        pi_doc = pi_ref.get()
        if pi_doc.exists:
            data = pi_doc.to_dict()
            print(f"✓ Found configuration for 'raspberry_pi_01'")
            print(f"  - Active Crop Profile: {data.get('activeCropProfileId')}")
            print(f"  - Status: {data.get('status')}")
        else:
            print("✗ Document 'raspberry_pi_01' NOT found in piConfigs.")

        # 2. Check sensorReadings
        print("\nChecking sensorReadings collection...")
        readings_ref = db.collection('sensorReadings')
        # Get the 5 most recent readings
        recent_readings = readings_ref.order_by('timestamp', direction=firestore.Query.DESCENDING).limit(5).stream()
        
        count = 0
        for reading in recent_readings:
            count += 1
            data = reading.to_dict()
            print(f"  [{count}] Timestamp: {data.get('timestamp')}, Crop: {data.get('crop_type')}, Temp: {data.get('air_temp_c')}°C")
        
        if count == 0:
            print("✗ No sensor readings found in 'sensorReadings' collection.")
        else:
            print(f"✓ Found {count} recent sensor readings.")

        # 3. Check cropProfiles
        print("\nChecking cropProfiles collection...")
        profiles = db.collection('cropProfiles').limit(3).stream()
        profile_list = [p.id for p in profiles]
        if profile_list:
            print(f"✓ Found crop profiles: {', '.join(profile_list)}")
        else:
            print("✗ No crop profiles found.")

    except Exception as e:
        print(f"✗ Verification failed: {e}")

if __name__ == "__main__":
    verify_sas_migration()
