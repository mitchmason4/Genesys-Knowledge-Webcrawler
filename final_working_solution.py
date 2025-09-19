#!/usr/bin/env python3
"""
Final working solution based on Genesys Cloud documentation research
"""

import json
import requests
import logging
import time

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

def create_workspace_if_needed(access_token, environment):
    """Create a workspace if none exists"""
    
    base_url = f"https://api.{environment}"
    
    # First check existing workspaces
    workspaces_url = f"{base_url}/api/v2/contentmanagement/workspaces"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(workspaces_url, headers=headers)
        
        if response.status_code == 200:
            workspaces = response.json()
            entities = workspaces.get('entities', [])
            
            if entities:
                workspace = entities[0]
                logger.info(f"Using existing workspace: {workspace['name']}")
                return workspace['id']
            else:
                logger.info("No workspaces found, creating one...")
                
                # Create a new workspace
                workspace_data = {
                    'name': 'Knowledge Base Import Workspace',
                    'description': 'Workspace for knowledge base content import'
                }
                
                create_response = requests.post(workspaces_url, headers=headers, json=workspace_data)
                
                if create_response.status_code == 200:
                    new_workspace = create_response.json()
                    logger.info(f"✅ Created workspace: {new_workspace['name']}")
                    return new_workspace['id']
                else:
                    logger.error(f"Failed to create workspace: {create_response.status_code}")
                    logger.error(f"Response: {create_response.text}")
                    return None
        else:
            logger.error(f"Failed to get workspaces: {response.status_code}")
            return None
            
    except Exception as e:
        logger.error(f"Error with workspaces: {e}")
        return None

def upload_document_to_workspace(access_token, environment, workspace_id, content, filename):
    """Upload document to workspace with correct format"""
    
    base_url = f"https://api.{environment}"
    upload_url = f"{base_url}/api/v2/contentmanagement/workspaces/{workspace_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Step 1: Create document metadata
    doc_metadata = {
        'name': filename,
        'filename': filename,
        'contentType': 'text/csv',
        'contentLength': len(content.encode('utf-8')),
        'workspace': {
            'id': workspace_id
        }
    }
    
    try:
        logger.info("Creating document metadata...")
        response = requests.post(upload_url, headers=headers, json=doc_metadata)
        
        if response.status_code == 200:
            doc_info = response.json()
            doc_id = doc_info.get('id')
            upload_destination = doc_info.get('uploadDestinationUri')
            
            logger.info(f"✅ Document metadata created: {doc_id}")
            
            if upload_destination:
                # Step 2: Upload content to destination
                logger.info("Uploading content...")
                upload_response = requests.put(
                    upload_destination,
                    headers={'Content-Type': 'text/csv'},
                    data=content.encode('utf-8')
                )
                
                if upload_response.status_code in [200, 201, 204]:
                    logger.info("✅ Content uploaded successfully")
                    
                    # Step 3: Finalize document
                    time.sleep(1)  # Brief pause for processing
                    return finalize_document(access_token, environment, doc_id)
                else:
                    logger.error(f"Content upload failed: {upload_response.status_code}")
                    return None
            else:
                logger.error("No upload destination provided")
                return None
        else:
            logger.error(f"Document metadata creation failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        return None

def finalize_document(access_token, environment, doc_id):
    """Finalize document after upload"""
    
    base_url = f"https://api.{environment}"
    doc_url = f"{base_url}/api/v2/contentmanagement/documents/{doc_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        # Get current document state
        response = requests.get(doc_url, headers=headers)
        
        if response.status_code == 200:
            doc_data = response.json()
            logger.info(f"Document status: {doc_data.get('uploadStatus', 'Unknown')}")
            
            # Document should be automatically finalized after upload
            return doc_id
        else:
            logger.info(f"Document check status: {response.status_code}")
            return doc_id  # Return ID anyway, might still work
            
    except Exception as e:
        logger.info(f"Document finalization info: {e}")
        return doc_id

def create_knowledge_import_job(access_token, environment, knowledge_base_id, upload_key):
    """Create knowledge base import job"""
    
    base_url = f"https://api.{environment}"
    import_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    import_data = {
        'importType': 'Articles',
        'uploadKey': upload_key,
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
            logger.info(f"✅ Import job created: {job_id}")
            return job_id
        else:
            logger.error(f"Import job creation failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating import job: {e}")
        return None

def monitor_import_job(access_token, environment, knowledge_base_id, job_id):
    """Monitor import job progress"""
    
    base_url = f"https://api.{environment}"
    status_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs/{job_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    max_attempts = 30  # 5 minutes max
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = requests.get(status_url, headers=headers)
            
            if response.status_code == 200:
                job_data = response.json()
                status = job_data.get('status')
                
                logger.info(f"Import status: {status}")
                
                if status == 'Completed':
                    logger.info("🎉 Import completed successfully!")
                    
                    # Show results
                    if 'importResult' in job_data:
                        result = job_data['importResult']
                        imported = result.get('importedCount', 0)
                        failed = result.get('failedCount', 0)
                        
                        logger.info(f"✅ Articles imported: {imported}")
                        if failed > 0:
                            logger.warning(f"⚠️  Articles failed: {failed}")
                    
                    return True
                    
                elif status == 'Failed':
                    logger.error("❌ Import failed")
                    if 'errorInformation' in job_data:
                        logger.error(f"Error: {job_data['errorInformation']}")
                    return False
                    
                elif status in ['Running', 'Pending', 'InProgress']:
                    logger.info(f"Import in progress... (attempt {attempt + 1}/{max_attempts})")
                    time.sleep(10)  # Wait 10 seconds
                    attempt += 1
                    
                else:
                    logger.warning(f"Unknown status: {status}")
                    time.sleep(10)
                    attempt += 1
                    
            else:
                logger.error(f"Failed to check status: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error checking status: {e}")
            return False
    
    logger.error("❌ Import job timed out")
    return False

def test_complete_workflow():
    """Test the complete import workflow"""
    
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
        logger.info("✅ Authentication successful")
        
        logger.info("\n" + "="*60)
        logger.info("COMPLETE KNOWLEDGE BASE IMPORT WORKFLOW")
        logger.info("="*60)
        
        # Step 1: Create/get workspace
        logger.info("\n1. Setting up workspace...")
        workspace_id = create_workspace_if_needed(access_token, config['genesys_cloud']['environment'])
        
        if not workspace_id:
            logger.error("❌ Failed to set up workspace")
            return
        
        # Step 2: Create test content
        logger.info("\n2. Creating test content...")
        csv_content = '''Title,Body,ExternalUrl
"Complete Workflow Test 1","This is the first test article using the complete workflow. It should contain this content and be visible after successful import.","https://example.com/workflow1"
"Complete Workflow Test 2","This is the second test article with substantial content. It demonstrates that the complete import process works correctly with multiple articles.","https://example.com/workflow2"'''
        
        logger.info(f"CSV content:\n{csv_content}")
        
        # Step 3: Upload document
        logger.info("\n3. Uploading document...")
        doc_id = upload_document_to_workspace(
            access_token,
            config['genesys_cloud']['environment'],
            workspace_id,
            csv_content,
            'knowledge_complete_test.csv'
        )
        
        if not doc_id:
            logger.error("❌ Failed to upload document")
            return
        
        # Step 4: Create import job
        logger.info("\n4. Creating import job...")
        job_id = create_knowledge_import_job(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id'],
            doc_id
        )
        
        if not job_id:
            logger.error("❌ Failed to create import job")
            return
        
        # Step 5: Monitor import
        logger.info("\n5. Monitoring import progress...")
        success = monitor_import_job(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id'],
            job_id
        )
        
        if success:
            logger.info("\n" + "🎉" * 20)
            logger.info("SUCCESS! KNOWLEDGE BASE IMPORT COMPLETED!")
            logger.info("🎉" * 20)
            logger.info("\nCheck your Genesys Cloud knowledge base for:")
            logger.info("- Complete Workflow Test 1")
            logger.info("- Complete Workflow Test 2")
            logger.info("\nThese articles should now contain actual content!")
        else:
            logger.error("\n❌ Import workflow failed")
        
    except Exception as e:
        logger.error(f"Workflow error: {e}")

if __name__ == "__main__":
    test_complete_workflow()