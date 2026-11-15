"""
Smart Agriculture System: Idempotent CSV Uploader
This script prevents duplicates by generating unique document IDs based on data content.
"""

import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd
from datetime import datetime
import logging
import time
import hashlib
import os
import sys
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SmartFirestoreUploader:
    def __init__(self, credentials_path, project_id):
        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate(credentials_path)
                firebase_admin.initialize_app(cred, {'projectId': project_id})
            self.db = firestore.client()
            logger.info(f"OK - Connected to Firestore Project: {project_id}")
        except Exception as e:
            logger.error(f"ERR - Initialization failed: {e}")
            raise

    def generate_unique_id(self, record, crop_id):
        """Generates a deterministic ID: hash(timestamp + crop_id)"""
        ts = str(record.get('timestamp', ''))
        unique_string = f"{ts}_{crop_id}"
        return hashlib.md5(unique_string.encode()).hexdigest()

    def upload_csv(self, csv_file_path, collection_name='sensorReadings', crop_id='amaranthus_001', batch_size=400, dry_run=True):
        if not os.path.exists(csv_file_path):
            logger.error(f"ERR - File not found: {csv_file_path}")
            return

        try:
            logger.info(f"--- Processing: {csv_file_path} (Crop: {crop_id}) ---")
            df = pd.read_csv(csv_file_path)
            
            # 1. Standardize and Cleanup
            df = df.fillna('null').replace('null', None)
            total_records = len(df)
            
            if dry_run:
                logger.info(f"DRY RUN - Would process {total_records} records for collection '{collection_name}'")
                # Sample the first record's ID
                sample = df.iloc[0].to_dict()
                sample_id = self.generate_unique_id(sample, crop_id)
                logger.info(f"DRY RUN - Example Doc ID: {sample_id}")
                return total_records

            # 2. Real Upload
            uploaded_count = 0
            for i in range(0, total_records, batch_size):
                batch = self.db.batch()
                chunk = df.iloc[i : i + batch_size].to_dict('records')
                
                for record in chunk:
                    # Standardize field names: Ensure crop_id is present
                    record['crop_id'] = crop_id
                    
                    # Remove legacy 'crop_type' if it exists to avoid redundancy
                    if 'crop_type' in record:
                        del record['crop_type']
                    
                    # Generate Deterministic ID for Idempotency
                    doc_id = self.generate_unique_id(record, crop_id)
                    doc_ref = self.db.collection(collection_name).document(doc_id)
                    
                    # Use set() to overwrite/merge instead of duplicating
                    batch.set(doc_ref, record)
                    uploaded_count += 1

                batch.commit()
                progress = (uploaded_count / total_records) * 100
                logger.info(f"Batch Progress: {uploaded_count}/{total_records} ({progress:.1f}%)")
                
                # Prevent 429 Rate Limits (Firestore free tier has limits)
                time.sleep(1.2)

            logger.info(f"DONE - Successfully uploaded {uploaded_count} records for {crop_id}")
            return uploaded_count
            
        except Exception as e:
            logger.error(f"ERR - Operation failed for {csv_file_path}: {e}")
            return 0

def main():
    parser = argparse.ArgumentParser(description="Smart Agriculture Firebase Uploader")
    parser.add_argument("--run", action="store_true", help="Actually perform the upload (default is dry-run)")
    parser.add_argument("--batch", type=int, default=400, help="Batch size for Firestore writes")
    args = parser.parse_args()

    # CONFIGURATION
    CRED_PATH = 'serviceAccountKey.json'
    PROJECT_ID = 'gen-lang-client-0092156800'
    COLLECTION = 'sensorReadings'
    
    # Dataset Registry
    datasets = [
        {'file': 'amaranthus_dataset_1_aligned.csv', 'crop': 'amaranthus_001'},
        {'file': 'amaranthus_3rd_part1_cleaned.csv', 'crop': 'amaranthus_001'},
        {'file': 'amaranthus_3rd_part2_cleaned.csv', 'crop': 'amaranthus_001'}
    ]

    print("\n" + "="*60)
    print("START - SMART FIREBASE UPLOADER: Multi-Crop Standardization")
    print("="*60)
    
    if not args.run:
        print("MODE: DRY RUN (No data will be sent to Firebase)")
        print("Run with '--run' to perform actual upload.\n")
    else:
        print("MODE: LIVE UPLOAD (Writing to Firestore)")
        print("Warning: This will consume your daily write quota.\n")

    try:
        uploader = SmartFirestoreUploader(CRED_PATH, PROJECT_ID)
        total_processed = 0
        
        for ds in datasets:
            count = uploader.upload_csv(
                ds['file'], 
                collection_name=COLLECTION, 
                crop_id=ds['crop'], 
                batch_size=args.batch,
                dry_run=not args.run
            )
            total_processed += count

        print("\n" + "="*60)
        status = "Uploaded" if args.run else "Verified"
        print(f"SUMMARY: {status} {total_processed} total records across {len(datasets)} files.")
        print("="*60 + "\n")


    except Exception as e:
        logger.error(f"Critical failure: {e}")

if __name__ == "__main__":
    main()
