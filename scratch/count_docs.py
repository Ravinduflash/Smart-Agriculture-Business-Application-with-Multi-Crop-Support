import firebase_admin
from firebase_admin import credentials, firestore
import os

def count_docs():
    cred_path = 'serviceAccountKey.json'
    if not os.path.exists(cred_path):
        print(f"Error: {cred_path} not found")
        return

    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    
    docs = db.collection('sensorReadings').get()
    print(f"Total documents in 'sensorReadings': {len(docs)}")

if __name__ == "__main__":
    count_docs()
