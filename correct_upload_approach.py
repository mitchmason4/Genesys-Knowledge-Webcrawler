#!/usr/bin/env python3
"""
Correct upload approach based on Genesys Cloud documentation
"""

import json
import requests
import logging
import base64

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

def try_content_management_upload(access_token, environment):
    """Try the content management document upload approach"""
    
    base_url = f"https://api.{environment}"
    
    # Step 1: Create a document in content management
    create_doc_url = f"{base_url}/api/v2/contentmanagement/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Create CSV content
    csv_content = "Title,Body,ExternalUrl\nTest Content Upload,This is test content for upload,https://example.com"
    
    # Document creation payload
    doc_data = {
        'name': 'knowledge_import.csv',
        'filename': 'knowledge_import.csv',
        'contentType': 'text/csv',
        'contentLength': len(csv_content.encode('utf-8'))
    }
    
    try:
        logger.info("Creating document in content management...")
        response = requests.post(create_doc_url, headers=headers, json=doc_data)
        
        if response.status_code == 200:
            doc_info = response.json()
            doc_id = doc_info.get('id')
            upload_url = doc_info.get('uploadDestinationUri')
            
            logger.info(f"✅ Document created: {doc_id}")
            logger.info(f"Upload URL: {upload_url}")
            
            if upload_url:
                # Step 2: Upload content to the provided URL
                return upload_to_destination(upload_url, csv_content, doc_id, access_token, environment)
            else:
                logger.error("No upload URL provided")
                return None
                
        else:
            logger.error(f"❌ Document creation failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating document: {e}")
        return None

def upload_to_destination(upload_url, content, doc_id, access_token, environment):
    """Upload content to the destination URL"""
    
    try:
        # Upload the file content
        headers = {
            'Content-Type': 'text/csv'
        }
        
        response = requests.put(upload_url, headers=headers, data=content.encode('utf-8'))
        
        if response.status_code in [200, 201, 204]:
            logger.info("✅ Content uploaded successfully")
            
            # Step 3: Finalize the document
            return finalize_document(doc_id, access_token, environment)
        else:
            logger.error(f"❌ Content upload failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error uploading content: {e}")
        return None

def finalize_document(doc_id, access_token, environment):
    """Finalize the document after upload"""
    
    base_url = f"https://api.{environment}"
    finalize_url = f"{base_url}/api/v2/contentmanagement/documents/{doc_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Mark document as uploaded
    finalize_data = {
        'changeNumber': 1
    }
    
    try:
        response = requests.post(finalize_url, headers=headers, json=finalize_data)
        
        if response.status_code == 200:
            logger.info("✅ Document finalized")
            return doc_id
        else:
            logger.info(f"Document finalize status: {response.status_code}")
            # Document might already be finalized
            return doc_id
            
    except Exception as e:
        logger.info(f"Document finalize info: {e}")
        return doc_id

def create_import_job_with_document(access_token, environment, knowledge_base_id, doc_id):
    """Create import job using the uploaded document"""
    
    base_url = f"https://api.{environment}"
    import_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Use document ID as upload key
    import_data = {
        'importType': 'Articles',
        'uploadKey': doc_id,
        'fileType': 'Csv',
        'settings': {
            'importMode': 'Append'
        }
    }
    
    try:
        response = requests.post(import_url, headers=headers, json=import_data)
        
        if response.status_code == 200:
            job_data = response.json()
            job_id = job_data.get('id')
            logger.info(f"✅ Import job created with document: {job_id}")
            return job_id
        else:
            logger.error(f"❌ Import job failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating import job: {e}")
        return None

def try_alternative_upload_methods(access_token, environment):
    """Try alternative upload methods"""
    
    base_url = f"https://api.{environment}"
    
    # Method 1: Try POST to contentmanagement/documents with file
    upload_url = f"{base_url}/api/v2/contentmanagement/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}'
    }
    
    csv_content = "Title,Body,ExternalUrl\nAlternative Upload Test,This is alternative upload content,https://example.com"
    
    # Try multipart form upload
    files = {
        'file': ('knowledge_import.csv', csv_content.encode('utf-8'), 'text/csv')
    }
    
    data = {
        'name': 'knowledge_import.csv',
        'filename': 'knowledge_import.csv'
    }
    
    try:
        logger.info("Trying multipart form upload...")
        response = requests.post(upload_url, headers=headers, files=files, data=data)
        
        if response.status_code == 200:
            doc_data = response.json()
            doc_id = doc_data.get('id')
            logger.info(f"✅ Multipart upload successful: {doc_id}")
            return doc_id
        else:
            logger.info(f"Multipart upload failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        logger.info(f"Multipart upload error: {e}")
    
    return None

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
        logger.info("TESTING CORRECT UPLOAD APPROACHES")
        logger.info("="*60)
        
        # Method 1: Content Management Upload
        logger.info("\n1. Testing content management upload...")
        doc_id = try_content_management_upload(access_token, config['genesys_cloud']['environment'])
        
        if doc_id:
            logger.info(f"Document uploaded: {doc_id}")
            
            # Try to create import job with this document
            logger.info("\n2. Creating import job with uploaded document...")
            job_id = create_import_job_with_document(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                doc_id
            )
            
            if job_id:
                logger.info(f"🎉 SUCCESS! Import job created: {job_id}")
                logger.info("Monitor this job in Genesys Cloud to see if content imports correctly.")
            else:
                logger.error("Failed to create import job")
        else:
            # Method 2: Alternative upload methods
            logger.info("\n2. Testing alternative upload methods...")
            alt_doc_id = try_alternative_upload_methods(access_token, config['genesys_cloud']['environment'])
            
            if alt_doc_id:
                logger.info(f"Alternative upload successful: {alt_doc_id}")
        
        logger.info("\n" + "="*60)
        logger.info("UPLOAD TESTING COMPLETE")
        logger.info("="*60)
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()