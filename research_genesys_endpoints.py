#!/usr/bin/env python3
"""
Research correct Genesys Cloud endpoints and permissions
"""

import json
import requests
import logging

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

def discover_available_endpoints(access_token, environment):
    """Discover what endpoints are available"""
    
    base_url = f"https://api.{environment}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Test various endpoint patterns
    test_endpoints = [
        # Upload endpoints
        "/api/v2/uploads",
        "/api/v2/contentmanagement/uploads",
        "/api/v2/knowledge/uploads",
        
        # Content management
        "/api/v2/contentmanagement/documents",
        "/api/v2/contentmanagement/workspaces",
        
        # Knowledge base specific
        "/api/v2/knowledge/knowledgebases",
        "/api/v2/knowledge/import",
        
        # Alternative versions
        "/api/v1/knowledge/knowledgebases",
        "/api/v3/knowledge/knowledgebases",
    ]
    
    available_endpoints = []
    
    for endpoint in test_endpoints:
        url = base_url + endpoint
        
        try:
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                logger.info(f"✅ Available: {endpoint}")
                available_endpoints.append(endpoint)
            elif response.status_code == 401:
                logger.info(f"🔒 Requires auth: {endpoint}")
            elif response.status_code == 403:
                logger.info(f"🚫 Forbidden: {endpoint}")
            elif response.status_code == 404:
                logger.info(f"❌ Not found: {endpoint}")
            else:
                logger.info(f"❓ Status {response.status_code}: {endpoint}")
                
        except Exception as e:
            logger.info(f"💥 Error: {endpoint} - {e}")
    
    return available_endpoints

def check_content_management_approach(access_token, environment):
    """Try content management approach"""
    
    base_url = f"https://api.{environment}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # First, try to get workspaces
    workspaces_url = f"{base_url}/api/v2/contentmanagement/workspaces"
    
    try:
        response = requests.get(workspaces_url, headers=headers)
        
        if response.status_code == 200:
            workspaces = response.json()
            logger.info(f"Found {len(workspaces.get('entities', []))} workspaces")
            
            if workspaces.get('entities'):
                workspace = workspaces['entities'][0]
                workspace_id = workspace['id']
                logger.info(f"Using workspace: {workspace['name']} ({workspace_id})")
                
                # Try to upload to this workspace
                return try_workspace_upload(access_token, environment, workspace_id)
        else:
            logger.info(f"Workspaces not accessible: {response.status_code}")
            
    except Exception as e:
        logger.info(f"Content management error: {e}")
    
    return False

def try_workspace_upload(access_token, environment, workspace_id):
    """Try uploading to a specific workspace"""
    
    base_url = f"https://api.{environment}"
    upload_url = f"{base_url}/api/v2/contentmanagement/workspaces/{workspace_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}'
    }
    
    # Create test CSV content
    csv_content = "Title,Body,ExternalUrl\nTest Upload,This is test content,https://example.com"
    
    files = {
        'file': ('test.csv', csv_content.encode('utf-8'), 'text/csv')
    }
    
    try:
        response = requests.post(upload_url, headers=headers, files=files)
        
        if response.status_code == 200:
            logger.info("✅ Workspace upload successful!")
            upload_data = response.json()
            logger.info(f"Upload response: {json.dumps(upload_data, indent=2)}")
            return upload_data.get('id')
        else:
            logger.info(f"Workspace upload failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        logger.info(f"Workspace upload error: {e}")
    
    return False

def try_direct_json_import(access_token, environment, knowledge_base_id):
    """Try importing directly with JSON instead of file upload"""
    
    base_url = f"https://api.{environment}"
    import_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try direct JSON import without file upload
    import_data = {
        'importType': 'Articles',
        'fileType': 'Json',
        'settings': {
            'importMode': 'Append'
        },
        'data': [
            {
                'title': 'Direct JSON Import Test',
                'body': 'This is content imported directly via JSON without file upload.',
                'externalUrl': 'https://example.com/direct'
            }
        ]
    }
    
    try:
        response = requests.post(import_url, headers=headers, json=import_data)
        
        if response.status_code == 200:
            logger.info("✅ Direct JSON import initiated!")
            job_data = response.json()
            return job_data.get('id')
        else:
            logger.info(f"Direct JSON import failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        logger.info(f"Direct JSON import error: {e}")
    
    return None

def check_oauth_scopes(access_token, environment):
    """Check what OAuth scopes we have"""
    
    base_url = f"https://api.{environment}"
    
    # Try to get token info
    token_url = f"{base_url}/api/v2/tokens/me"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(token_url, headers=headers)
        
        if response.status_code == 200:
            token_info = response.json()
            logger.info("Token information:")
            logger.info(f"Organization: {token_info.get('organization', {}).get('name', 'Unknown')}")
            
            if 'scope' in token_info:
                scopes = token_info['scope']
                logger.info(f"OAuth scopes: {scopes}")
                
                # Check for required scopes
                required_scopes = ['knowledge', 'knowledge:readonly', 'contentmanagement', 'uploads']
                missing_scopes = []
                
                for scope in required_scopes:
                    if scope not in scopes:
                        missing_scopes.append(scope)
                
                if missing_scopes:
                    logger.warning(f"Missing scopes: {missing_scopes}")
                else:
                    logger.info("✅ All required scopes present")
            else:
                logger.info("No scope information available")
                
        else:
            logger.info(f"Cannot get token info: {response.status_code}")
            
    except Exception as e:
        logger.info(f"Token info error: {e}")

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
        logger.info("GENESYS CLOUD API RESEARCH")
        logger.info("="*60)
        
        # Check OAuth scopes
        logger.info("\n1. Checking OAuth scopes...")
        check_oauth_scopes(access_token, config['genesys_cloud']['environment'])
        
        # Discover available endpoints
        logger.info("\n2. Discovering available endpoints...")
        available = discover_available_endpoints(access_token, config['genesys_cloud']['environment'])
        
        # Try content management approach
        logger.info("\n3. Testing content management approach...")
        check_content_management_approach(access_token, config['genesys_cloud']['environment'])
        
        # Try direct JSON import
        logger.info("\n4. Testing direct JSON import...")
        job_id = try_direct_json_import(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        if job_id:
            logger.info(f"Direct JSON import job created: {job_id}")
        
        logger.info("\n" + "="*60)
        logger.info("RESEARCH COMPLETE")
        logger.info("="*60)
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()