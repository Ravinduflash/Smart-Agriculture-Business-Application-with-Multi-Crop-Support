"""
Complete Guide: Upload Historical CSV Data to Cloud Firestore
Author: Smart Agriculture System

Prerequisites:
1. Install dependencies: pip install firebase-admin pandas
2. Ensure you have the serviceAccountKey.json for the target project
3. Update CREDENTIALS_PATH, PROJECT_ID, and CSV_FILE below
"""

import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd
from datetime import datetime
import logging
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FirestoreDataUploader:
    """
    Handles uploading historical CSV data directly into Cloud Firestore
    """
    
    def __init__(self, credentials_path, project_id):
        """
        Initialize Firebase Firestore connection
        """
        try:
            # Check if default app is already initialized to prevent errors
            if not firebase_admin._apps:
                cred = credentials.Certificate(credentials_path)
                firebase_admin.initialize_app(cred, {
                    'projectId': project_id
                })
            self.db = firestore.client()
            logger.info(f"✓ Connected to Firestore project: {project_id}")
        except Exception as e:
            logger.error(f"✗ Firebase initialization failed: {e}")
            raise

    def upload_with_batch_processing(self, csv_file_path, collection_name='sensorReadings', crop_id='amaranthus_001'):
        """
        Upload CSV data to Firestore using batched writes.
        Firestore supports a maximum of 500 writes per batch.
        """
        try:
            logger.info(f"Reading CSV file: {csv_file_path}")
            df = pd.read_csv(csv_file_path)
            total_records = len(df)
            
            # Replace all NaN/null values with None for Firestore compatibility
            df = df.fillna('null')
            df = df.replace('null', None)
            
            # Firestore limit is 500 operations per batch
            batch_size = 400 
            
            for i in range(0, total_records, batch_size):
                batch = self.db.batch()
                batch_df = df.iloc[i:i+batch_size]
                batch_data = batch_df.to_dict('records')
                
                for record in batch_data:
                    # Inject the crop_id to ensure it matches the frontend dashboard filtering
                    record['crop_id'] = crop_id
                    
                    # Ensure there is a timestamp field
                    if 'timestamp' not in record:
                        record['timestamp'] = datetime.utcnow().isoformat()
                        
                    # Create a new document reference with an auto-generated ID
                    doc_ref = self.db.collection(collection_name).document()
                    batch.set(doc_ref, record)
                    
                # Commit the batch
                batch.commit()
                logger.info(f"✓ Uploaded batch {i//batch_size + 1} ({len(batch_data)} records)")
            
            logger.info(f"✓ Success! All {total_records} records uploaded to Firestore collection '{collection_name}'.")
            return True
            
        except FileNotFoundError:
            logger.error(f"✗ CSV file not found: {csv_file_path}")
            return False
        except Exception as e:
            logger.error(f"✗ Batch upload failed: {e}")
            return False


if __name__ == "__main__":
    # ============================================
    # CONFIGURATION - UPDATE THESE VALUES
    # ============================================
    # Use relative paths or exact absolute paths
    CREDENTIALS_PATH = r'serviceAccountKey.json'
    
    # ⚠️ WARNING: You requested to upload this to sas-web-app-e7cc5.
    # Note that your React Web App currently reads from 'gen-lang-client-0092156800'. 
    # If you want this data to show up on the frontend, change this back to gen-lang-client-0092156800.
    PROJECT_ID = 'sas-web-app-e7cc5' 
    
    CSV_FILE = r'amaranthus dataset 1 from 6 -19  to 7-22.csv'
    
    # The ID of the crop profile these readings belong to
    CROP_ID = 'amaranthus_001' 
    
    print("=" * 60)
    print("CSV to Cloud Firestore Uploader")
    print("=" * 60)
    
    try:
        # Create uploader instance
        uploader = FirestoreDataUploader(CREDENTIALS_PATH, PROJECT_ID)
        
        # Upload using batched writes
        uploader.upload_with_batch_processing(CSV_FILE, collection_name='sensorReadings', crop_id=CROP_ID)
        
    except Exception as e:
        logger.error(f"✗ Script execution failed: {e}")
        print("\nPlease check:")
        print("1. serviceAccountKey.json is in the correct folder")
        print("2. PROJECT_ID matches your Firebase project")
        print("3. CSV file exists in the specified location")
