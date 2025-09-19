#!/usr/bin/env python3
"""
Final diagnosis - try to understand the root cause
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

def check_existing_published_article(access_token, environment, knowledge_base_id):
    """Check if there are any published articles we can examine"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Look for published articles only
    params = {
        'pageSize': 10,
        'state': 'Published'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            articles = data.get('entities', [])
            
            logger.info(f"Found {len(articles)} published articles")
            
            if articles:
                # Try to retrieve the first published article
                article = articles[0]
                article_id = article['id']
                logger.info(f"Examining published article: {article['title']} (ID: {article_id})")
                
                # Try to get its content
                return examine_article_structure(access_token, environment, knowledge_base_id, article_id)
            else:
                logger.info("No published articles found to examine")
                return None
        else:
            logger.error(f"Failed to get published articles: {response.status_code}")
            return None
            
    except Exception as e:
        logger.error(f"Error checking published articles: {e}")
        return None

def examine_article_structure(access_token, environment, knowledge_base_id, article_id):
    """Examine the structure of an existing article"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try different expand options
    expand_options = ['', 'article', 'faq', 'variations', 'article,variations', 'faq,variations']
    
    for expand in expand_options:
        params = {'expand': expand} if expand else {}
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                article_data = response.json()
                logger.info(f"✅ Successfully retrieved with expand='{expand}'")
                logger.info(f"Article structure: {json.dumps(article_data, indent=2)}")
                return article_data
            else:
                logger.info(f"Failed with expand='{expand}': {response.status_code}")
                
        except Exception as e:
            logger.info(f"Error with expand='{expand}': {e}")
    
    return None

def try_import_approach(access_token, environment, knowledge_base_id):
    """Try using the import API instead of direct creation"""
    
    # Check if there's an import endpoint
    import_url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try to create an import job
    import_data = {
        'importType': 'Articles',
        'uploadKey': 'test-upload'  # This might not work without actual file upload
    }
    
    try:
        response = requests.post(import_url, headers=headers, json=import_data)
        logger.info(f"Import API response: {response.status_code}")
        
        if response.status_code != 404:
            logger.info(f"Import API exists: {response.text}")
        else:
            logger.info("Import API not available or different endpoint")
            
    except Exception as e:
        logger.info(f"Import API test failed: {e}")

def check_api_versions(access_token, environment):
    """Check what API versions are available"""
    
    # Try different API versions
    versions = ['v1', 'v2', 'v3']
    
    for version in versions:
        url = f"https://api.{environment}/api/{version}/knowledge"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers)
            logger.info(f"API {version}: Status {response.status_code}")
            
            if response.status_code == 200:
                logger.info(f"API {version} is available")
            
        except Exception as e:
            logger.info(f"API {version} test failed: {e}")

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
        logger.info("FINAL DIAGNOSIS - ROOT CAUSE ANALYSIS")
        logger.info("="*60)
        
        # Check API versions
        logger.info("\n1. Checking API versions...")
        check_api_versions(access_token, config['genesys_cloud']['environment'])
        
        # Check existing published articles
        logger.info("\n2. Examining existing published articles...")
        existing_article = check_existing_published_article(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Try import approach
        logger.info("\n3. Testing import API...")
        try_import_approach(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        logger.info("\n" + "="*60)
        logger.info("DIAGNOSIS SUMMARY:")
        logger.info("="*60)
        logger.info("1. Articles are being created (200 responses)")
        logger.info("2. Articles cannot be retrieved immediately (404 responses)")
        logger.info("3. Knowledge base shows 70+ articles but FAQ count is 0")
        logger.info("4. Manual publishing fails due to empty content")
        logger.info("")
        logger.info("POSSIBLE CAUSES:")
        logger.info("- Draft articles are not accessible via API")
        logger.info("- Content is not being stored in the expected format")
        logger.info("- Knowledge base configuration prevents content storage")
        logger.info("- API version or endpoint mismatch")
        logger.info("- Missing required fields or permissions")
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()