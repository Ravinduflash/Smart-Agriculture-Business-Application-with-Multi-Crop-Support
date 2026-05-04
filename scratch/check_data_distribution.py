import firebase_admin
from firebase_admin import credentials, firestore
import os

def check_distribution():
    cred_path = 'serviceAccountKey.json'
    if not os.path.exists(cred_path):
        print(f"Error: {cred_path} not found")
        return

    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    
    docs = db.collection('sensorReadings').stream()
    
    counts = {}
    for doc in docs:
        data = doc.to_dict()
        cid = data.get('crop_id', 'unknown')
        counts[cid] = counts.get(cid, 0) + 1
        
    print("Crop ID distribution:")
    for cid, count in counts.items():
        print(f"  {cid}: {count}")

if __name__ == "__main__":
    check_distribution()
