#!/usr/bin/env python3
"""
Test the import workflow for adding content to knowledge base
"""

import json
import requests
import logging
import csv
import io

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_config():
    """Load configuration"""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error("config.json not found")
        return None

def authenticate(client_id, client_secret, environment):
    """Authenticate with Genesys Cloud"""
    auth_url = f"https://login.{environment}/oauth/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': client_id,
        'client_secret': client_secret
    }
    
    response = requests.post(auth_url, data=data)
    response.raise_for_status()
    
    return response.json()['access_token']

def create_csv_content():
    """Create CSV content for import"""
    
    # Create CSV data for knowledge base import
    csv_data = [
        ['Title', 'Body', 'ExternalUrl'],
        ['Test Import Article 1', 'This is content imported via CSV. It should be visible after import.', 'https://example.com/import1'],
        ['Test Import Article 2', 'This is another test article with substantial content that should be stored properly.', 'https://example.com/import2']
    ]
    
    # Convert to CSV string
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(csv_data)
    csv_content = output.getvalue()
    output.close()
    
    return csv_content

def upload_file_for_import(access_token, environment):
    """Upload a file for knowledge base import"""
    
    # First, we need to upload the file
    upload_url = f"https://api.{environment}/api/v2/uploads"
    
    headers = {
        'Authorization': f'Bearer {access_token}'
    }
    
    # Create CSV content
    csv_content = create_csv_content()
    logger.info(f"CSV content:\n{csv_content}")
    
    # Upload the file
    files = {
        'file': ('knowledge_import.csv', csv_content, 'text/csv')
    }
    
    try:
        response = requests.post(upload_url, headers=headers, files=files)
        
        if response.status_code == 200:
            upload_data = response.json()
            upload_key = upload_data.get('key')
            logger.info(f"✅ File uploaded successfully. Upload key: {upload_key}")
            return upload_key
        else:
            logger.error(f"❌ File upload failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        return None

def create_import_job(access_token, environment, knowledge_base_id, upload_key):
    """Create an import job using the uploaded file"""
    
    import_url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    import_data = {
        'importType': 'Articles',
        'uploadKey': upload_key,
        'fileType': 'Csv',
        'settings': {
            'importMode': 'Append'  # or 'Replace'
        }
    }
    
    try:
        response = requests.post(import_url, headers=headers, json=import_data)
        
        if response.status_code == 200:
            job_data = response.json()
            job_id = job_data.get('id')
            logger.info(f"✅ Import job created successfully. Job ID: {job_id}")
            logger.info(f"Job details: {json.dumps(job_data, indent=2)}")
            return job_id
        else:
            logger.error(f"❌ Import job creation failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating import job: {e}")
        return None

def check_import_job_status(access_token, environment, knowledge_base_id, job_id):
    """Check the status of an import job"""
    
    status_url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs/{job_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(status_url, headers=headers)
        
        if response.status_code == 200:
            job_data = response.json()
            status = job_data.get('status')
            logger.info(f"Import job status: {status}")
            
            if status == 'Completed':
                logger.info("✅ Import completed successfully!")
                logger.info(f"Job details: {json.dumps(job_data, indent=2)}")
                return True
            elif status == 'Failed':
                logger.error("❌ Import job failed")
                logger.error(f"Error details: {job_data.get('errorInformation', 'No error details')}")
                return False
            else:
                logger.info(f"Import job in progress: {status}")
                return None  # Still processing
        else:
            logger.error(f"Failed to check job status: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error checking job status: {e}")
        return False

def main():
    config = load_config()
    if not config:
        return
    
    try:
        # Authenticate
        access_token = authenticate(
            config['genesys_cloud']['client_id'],
            config['genesys_cloud']['client_secret'],
            config['genesys_cloud']['environment']
        )
        logger.info("Authentication successful")
        
        logger.info("\n" + "="*60)
        logger.info("TESTING IMPORT WORKFLOW")
        logger.info("="*60)
        
        # Step 1: Upload file
        logger.info("\n1. Uploading CSV file...")
        upload_key = upload_file_for_import(access_token, config['genesys_cloud']['environment'])
        
        if not upload_key:
            logger.error("File upload failed. Cannot proceed with import.")
            return
        
        # Step 2: Create import job
        logger.info("\n2. Creating import job...")
        job_id = create_import_job(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id'],
            upload_key
        )
        
        if not job_id:
            logger.error("Import job creation failed.")
            return
        
        # Step 3: Monitor job status
        logger.info("\n3. Monitoring import job...")
        import time
        
        for i in range(10):  # Check up to 10 times
            time.sleep(2)  # Wait 2 seconds between checks
            
            status = check_import_job_status(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                job_id
            )
            
            if status is True:
                logger.info("✅ Import completed successfully!")
                logger.info("Please check your knowledge base for the imported articles.")
                break
            elif status is False:
                logger.error("❌ Import failed.")
                break
            else:
                logger.info(f"Checking again in 2 seconds... (attempt {i+1}/10)")
        
        logger.info("\n" + "="*60)
        logger.info("IMPORT TEST COMPLETE")
        logger.info("If successful, check Genesys Cloud for articles:")
        logger.info("- Test Import Article 1")
        logger.info("- Test Import Article 2")
        logger.info("These should contain actual content if import worked.")
        logger.info("="*60)
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()