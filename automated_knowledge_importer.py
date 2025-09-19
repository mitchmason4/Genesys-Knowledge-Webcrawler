#!/usr/bin/env python3
"""
Complete automated knowledge base importer for Genesys Cloud
Uses the correct import workflow with proper permissions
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
    """Complete Genesys Cloud Knowledge Base importer with proper workflow"""
    
    def __init__(self, client_id: str, client_secret: str, environment: str, knowledge_base_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.environment = environment
        self.knowledge_base_id = knowledge_base_id
        self.access_token = None
        self.base_url = f"https://api.{environment}"
        self.workspace_id = None
    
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
        logger.info("✅ Authentication successful")
    
    def setup_workspace(self):
        """Set up workspace for content management"""
        if not self.access_token:
            self.authenticate()
        
        # Get existing workspaces
        workspaces_url = f"{self.base_url}/api/v2/contentmanagement/workspaces"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(workspaces_url, headers=headers)
            
            if response.status_code == 200:
                workspaces = response.json()
                entities = workspaces.get('entities', [])
                
                if entities:
                    # Use first available workspace
                    workspace = entities[0]
                    self.workspace_id = workspace['id']
                    logger.info(f"✅ Using workspace: {workspace['name']}")
                    return True
                else:
                    # Try to create a workspace
                    return self._create_workspace()
            else:
                logger.error(f"❌ Cannot access workspaces: {response.status_code}")
                logger.error("This usually means missing 'contentmanagement' scope")
                return False
                
        except Exception as e:
            logger.error(f"Workspace setup error: {e}")
            return False
    
    def _create_workspace(self):
        """Create a new workspace"""
        workspaces_url = f"{self.base_url}/api/v2/contentmanagement/workspaces"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        workspace_data = {
            'name': 'Knowledge Base Import',
            'description': 'Workspace for automated knowledge base content import'
        }
        
        try:
            response = requests.post(workspaces_url, headers=headers, json=workspace_data)
            
            if response.status_code == 200:
                workspace = response.json()
                self.workspace_id = workspace['id']
                logger.info(f"✅ Created workspace: {workspace['name']}")
                return True
            else:
                logger.error(f"❌ Cannot create workspace: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Workspace creation error: {e}")
            return False
    
    def create_csv_content(self, articles: List[Dict]) -> str:
        """Create CSV content for import"""
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        
        # CSV header for Genesys Cloud
        writer.writerow(['Title', 'Body', 'ExternalUrl'])
        
        # Write articles
        for article in articles:
            title = article.get('title', '').strip()
            content = article.get('content', '').strip()
            url = article.get('url', '').strip()
            
            # Clean title for Genesys Cloud compatibility
            invalid_chars = ['~', '`', '^', '*', '=', '|', '<', '>']
            for char in invalid_chars:
                title = title.replace(char, '-')
            
            writer.writerow([title, content, url])
        
        csv_content = output.getvalue()
        output.close()
        
        logger.info(f"✅ Created CSV with {len(articles)} articles")
        return csv_content
    
    def upload_document(self, content: str, filename: str = 'knowledge_import.csv') -> Optional[str]:
        """Upload document to workspace"""
        if not self.workspace_id:
            if not self.setup_workspace():
                return None
        
        upload_url = f"{self.base_url}/api/v2/contentmanagement/workspaces/{self.workspace_id}/documents"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Create document metadata
        doc_metadata = {
            'name': filename,
            'filename': filename,
            'contentType': 'text/csv',
            'contentLength': len(content.encode('utf-8')),
            'workspace': {
                'id': self.workspace_id
            }
        }
        
        try:
            logger.info("📤 Uploading document...")
            response = requests.post(upload_url, headers=headers, json=doc_metadata)
            
            if response.status_code == 200:
                doc_info = response.json()
                doc_id = doc_info.get('id')
                upload_destination = doc_info.get('uploadDestinationUri')
                
                logger.info(f"✅ Document created: {doc_id}")
                
                if upload_destination:
                    # Upload content
                    upload_response = requests.put(
                        upload_destination,
                        headers={'Content-Type': 'text/csv'},
                        data=content.encode('utf-8')
                    )
                    
                    if upload_response.status_code in [200, 201, 204]:
                        logger.info("✅ Content uploaded successfully")
                        time.sleep(2)  # Allow processing time
                        return doc_id
                    else:
                        logger.error(f"❌ Content upload failed: {upload_response.status_code}")
                        return None
                else:
                    logger.error("❌ No upload destination provided")
                    return None
            else:
                logger.error(f"❌ Document creation failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Document upload error: {e}")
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
        
        import_data = {
            'importType': 'Articles',
            'uploadKey': upload_key,
            'fileType': 'Csv',
            'settings': {
                'importMode': 'Append'  # Options: Append, Replace
            }
        }
        
        try:
            logger.info("🚀 Creating import job...")
            response = requests.post(import_url, headers=headers, json=import_data)
            
            if response.status_code == 200:
                job_data = response.json()
                job_id = job_data.get('id')
                logger.info(f"✅ Import job created: {job_id}")
                return job_id
            else:
                logger.error(f"❌ Import job creation failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Import job creation error: {e}")
            return None
    
    def monitor_import_job(self, job_id: str, max_wait_minutes: int = 10) -> bool:
        """Monitor import job until completion"""
        if not self.access_token:
            self.authenticate()
        
        status_url = f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/import/jobs/{job_id}"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        max_attempts = max_wait_minutes * 6  # Check every 10 seconds
        attempt = 0
        
        logger.info("⏳ Monitoring import progress...")
        
        while attempt < max_attempts:
            try:
                response = requests.get(status_url, headers=headers)
                
                if response.status_code == 200:
                    job_data = response.json()
                    status = job_data.get('status')
                    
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
                                
                                # Show error details if available
                                if 'errors' in result:
                                    logger.warning("Error details:")
                                    for error in result['errors'][:5]:  # Show first 5 errors
                                        logger.warning(f"  - {error}")
                        
                        return True
                        
                    elif status == 'Failed':
                        logger.error("❌ Import failed")
                        if 'errorInformation' in job_data:
                            logger.error(f"Error: {job_data['errorInformation']}")
                        return False
                        
                    elif status in ['Running', 'Pending', 'InProgress']:
                        if attempt % 6 == 0:  # Log every minute
                            logger.info(f"⏳ Import in progress... ({attempt//6 + 1}/{max_wait_minutes} min)")
                        time.sleep(10)
                        attempt += 1
                        
                    else:
                        logger.warning(f"Unknown status: {status}")
                        time.sleep(10)
                        attempt += 1
                        
                else:
                    logger.error(f"❌ Failed to check status: {response.status_code}")
                    return False
                    
            except Exception as e:
                logger.error(f"Status check error: {e}")
                return False
        
        logger.error("❌ Import job timed out")
        return False
    
    def import_articles(self, articles: List[Dict]) -> bool:
        """Complete import workflow"""
        logger.info(f"🚀 Starting import of {len(articles)} articles")
        
        try:
            # Step 1: Create CSV content
            csv_content = self.create_csv_content(articles)
            
            # Step 2: Upload document
            doc_id = self.upload_document(csv_content)
            if not doc_id:
                logger.error("❌ Failed to upload document")
                return False
            
            # Step 3: Create import job
            job_id = self.create_import_job(doc_id)
            if not job_id:
                logger.error("❌ Failed to create import job")
                return False
            
            # Step 4: Monitor completion
            success = self.monitor_import_job(job_id)
            
            if success:
                logger.info("🎉 KNOWLEDGE BASE IMPORT COMPLETED SUCCESSFULLY!")
                logger.info("Articles should now be visible in Genesys Cloud with content.")
            else:
                logger.error("❌ Knowledge base import failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Import workflow error: {e}")
            return False

def load_existing_articles():
    """Load articles from the existing knowledge_articles.json file"""
    try:
        with open('knowledge_articles.json', 'r', encoding='utf-8') as f:
            articles = json.load(f)
        
        logger.info(f"📚 Loaded {len(articles)} articles from knowledge_articles.json")
        return articles
        
    except FileNotFoundError:
        logger.error("❌ knowledge_articles.json not found")
        logger.error("Please run the web crawler first to generate content")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON in knowledge_articles.json: {e}")
        return None

def main():
    """Main function to run the automated import"""
    
    # Load configuration
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("❌ config.json not found")
        return False
    
    # Load existing articles
    articles = load_existing_articles()
    if not articles:
        return False
    
    # Initialize importer
    importer = GenesysKnowledgeImporter(
        client_id=config['genesys_cloud']['client_id'],
        client_secret=config['genesys_cloud']['client_secret'],
        environment=config['genesys_cloud']['environment'],
        knowledge_base_id=config['genesys_cloud']['knowledge_base_id']
    )
    
    logger.info("\n" + "="*60)
    logger.info("AUTOMATED KNOWLEDGE BASE IMPORT")
    logger.info("="*60)
    
    # Run import
    success = importer.import_articles(articles)
    
    if success:
        logger.info("\n" + "🎉" * 20)
        logger.info("SUCCESS! Your knowledge base has been updated!")
        logger.info("🎉" * 20)
        logger.info("\nCheck your Genesys Cloud knowledge base to see the imported articles.")
    else:
        logger.error("\n❌ Import failed. Check the logs above for details.")
        logger.error("If you see permission errors, run: python3 verify_permissions.py")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)