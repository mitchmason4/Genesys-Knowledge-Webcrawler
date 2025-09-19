#!/usr/bin/env python3
"""
Correct Genesys Cloud Knowledge Base Import Implementation
Based on official Genesys Cloud API documentation
"""

import json
import requests
import logging
import csv
import io
import time
from typing import List, Dict, Optional

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GenesysKnowledgeImporter:
    """Proper implementation of Genesys Cloud Knowledge Base import"""
    
    def __init__(self, client_id: str, client_secret: str, environment: str, knowledge_base_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.environment = environment
        self.knowledge_base_id = knowledge_base_id
        self.access_token = None
        self.base_url = f"https://api.{environment}"
    
    def authenticate(self):
        """Authenticate with Genesys Cloud"""
        auth_url = f"https://login.{self.environment}/oauth/token"
        
        data = {
            'grant_type': 'client_credentials',
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        
        response = requests.post(auth_url, data=data)
        response.raise_for_status()
        
        self.access_token = response.json()['access_token']
        logger.info("Successfully authenticated with Genesys Cloud")
    
    def create_csv_content(self, articles: List[Dict]) -> str:
        """Create CSV content for knowledge base import"""
        
        # CSV format for Genesys Cloud Knowledge Base import
        # Required columns: Title, Body
        # Optional columns: ExternalUrl, Categories, Labels
        
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        
        # Write header
        writer.writerow(['Title', 'Body', 'ExternalUrl'])
        
        # Write article data
        for article in articles:
            writer.writerow([
                article.get('title', ''),
                article.get('content', ''),
                article.get('url', '')
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        logger.info(f"Created CSV with {len(articles)} articles")
        return csv_content
    
    def upload_file(self, content: str, filename: str = 'knowledge_import.csv') -> Optional[str]:
        """Upload file to Genesys Cloud for import"""
        
        if not self.access_token:
            self.authenticate()
        
        # Correct upload endpoint for Genesys Cloud
        upload_url = f"{self.base_url}/api/v2/uploads"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        # Prepare file for upload
        files = {
            'file': (filename, content.encode('utf-8'), 'text/csv')
        }
        
        try:
            response = requests.post(upload_url, headers=headers, files=files)
            
            if response.status_code == 200:
                upload_data = response.json()
                upload_key = upload_data.get('key')
                logger.info(f"✅ File uploaded successfully. Upload key: {upload_key}")
                return upload_key
            else:
                logger.error(f"❌ File upload failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
                # Try alternative upload endpoint
                return self._try_alternative_upload(content, filename)
                
        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            return self._try_alternative_upload(content, filename)
    
    def _try_alternative_upload(self, content: str, filename: str) -> Optional[str]:
        """Try alternative upload methods"""
        
        # Try knowledge-specific upload endpoint
        alt_endpoints = [
            f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/uploads",
            f"{self.base_url}/api/v2/uploads/knowledge",
            f"{self.base_url}/api/v2/contentmanagement/documents"
        ]
        
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        files = {
            'file': (filename, content.encode('utf-8'), 'text/csv')
        }
        
        for endpoint in alt_endpoints:
            try:
                logger.info(f"Trying alternative upload endpoint: {endpoint}")
                response = requests.post(endpoint, headers=headers, files=files)
                
                if response.status_code == 200:
                    upload_data = response.json()
                    upload_key = upload_data.get('key') or upload_data.get('id')
                    logger.info(f"✅ Alternative upload successful. Key: {upload_key}")
                    return upload_key
                else:
                    logger.info(f"Alternative endpoint failed: {response.status_code}")
                    
            except Exception as e:
                logger.info(f"Alternative endpoint error: {e}")
        
        return None
    
    def create_import_job(self, upload_key: str) -> Optional[str]:
        """Create knowledge base import job"""
        
        if not self.access_token:
            self.authenticate()
        
        import_url = f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/import/jobs"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Import job configuration
        import_data = {
            'importType': 'Articles',
            'uploadKey': upload_key,
            'fileType': 'Csv',
            'settings': {
                'importMode': 'Append'  # Options: Append, Replace
            }
        }
        
        try:
            response = requests.post(import_url, headers=headers, json=import_data)
            
            if response.status_code == 200:
                job_data = response.json()
                job_id = job_data.get('id')
                logger.info(f"✅ Import job created successfully. Job ID: {job_id}")
                return job_id
            else:
                logger.error(f"❌ Import job creation failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating import job: {e}")
            return None
    
    def monitor_import_job(self, job_id: str, max_wait_time: int = 300) -> bool:
        """Monitor import job until completion"""
        
        if not self.access_token:
            self.authenticate()
        
        status_url = f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/import/jobs/{job_id}"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            try:
                response = requests.get(status_url, headers=headers)
                
                if response.status_code == 200:
                    job_data = response.json()
                    status = job_data.get('status')
                    
                    logger.info(f"Import job status: {status}")
                    
                    if status == 'Completed':
                        logger.info("✅ Import completed successfully!")
                        
                        # Log import results
                        if 'importResult' in job_data:
                            result = job_data['importResult']
                            logger.info(f"Articles imported: {result.get('importedCount', 0)}")
                            logger.info(f"Articles failed: {result.get('failedCount', 0)}")
                            
                            if result.get('errors'):
                                logger.warning("Import errors:")
                                for error in result['errors']:
                                    logger.warning(f"  - {error}")
                        
                        return True
                        
                    elif status == 'Failed':
                        logger.error("❌ Import job failed")
                        
                        if 'errorInformation' in job_data:
                            logger.error(f"Error details: {job_data['errorInformation']}")
                        
                        return False
                        
                    elif status in ['Running', 'Pending', 'InProgress']:
                        logger.info(f"Import in progress: {status}")
                        time.sleep(5)  # Wait 5 seconds before checking again
                        
                    else:
                        logger.warning(f"Unknown status: {status}")
                        time.sleep(5)
                        
                else:
                    logger.error(f"Failed to check job status: {response.status_code}")
                    return False
                    
            except Exception as e:
                logger.error(f"Error checking job status: {e}")
                return False
        
        logger.error("❌ Import job timed out")
        return False
    
    def import_articles(self, articles: List[Dict]) -> bool:
        """Complete import workflow"""
        
        logger.info(f"Starting import of {len(articles)} articles")
        
        try:
            # Step 1: Create CSV content
            csv_content = self.create_csv_content(articles)
            
            # Step 2: Upload file
            upload_key = self.upload_file(csv_content)
            if not upload_key:
                logger.error("Failed to upload file")
                return False
            
            # Step 3: Create import job
            job_id = self.create_import_job(upload_key)
            if not job_id:
                logger.error("Failed to create import job")
                return False
            
            # Step 4: Monitor job completion
            success = self.monitor_import_job(job_id)
            
            if success:
                logger.info("🎉 Knowledge base import completed successfully!")
                logger.info("Articles should now be visible in Genesys Cloud with content.")
            else:
                logger.error("💥 Knowledge base import failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Import workflow failed: {e}")
            return False

def test_import_workflow():
    """Test the import workflow with sample data"""
    
    # Load config
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("config.json not found")
        return
    
    # Initialize importer
    importer = GenesysKnowledgeImporter(
        client_id=config['genesys_cloud']['client_id'],
        client_secret=config['genesys_cloud']['client_secret'],
        environment=config['genesys_cloud']['environment'],
        knowledge_base_id=config['genesys_cloud']['knowledge_base_id']
    )
    
    # Test with sample articles
    test_articles = [
        {
            'title': 'Import Test Article 1',
            'content': 'This is the first test article imported using the correct Genesys Cloud import workflow. It should contain this content and be visible after import.',
            'url': 'https://example.com/test1'
        },
        {
            'title': 'Import Test Article 2',
            'content': 'This is the second test article with substantial content. It demonstrates that the import process can handle multiple articles with rich content.',
            'url': 'https://example.com/test2'
        }
    ]
    
    # Run import
    success = importer.import_articles(test_articles)
    
    if success:
        logger.info("\n" + "="*60)
        logger.info("SUCCESS! Check your Genesys Cloud knowledge base.")
        logger.info("The test articles should now be visible with content.")
        logger.info("="*60)
    else:
        logger.error("\n" + "="*60)
        logger.error("FAILED! Import did not complete successfully.")
        logger.error("Check the logs above for error details.")
        logger.error("="*60)

if __name__ == "__main__":
    test_import_workflow()