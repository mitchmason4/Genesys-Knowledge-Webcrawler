#!/usr/bin/env python3
"""
Deep investigation into Genesys Cloud Knowledge Base API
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

def get_knowledge_base_details(access_token, environment, knowledge_base_id):
    """Get detailed information about the knowledge base"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            kb_data = response.json()
            logger.info("Knowledge Base Details:")
            logger.info(f"Name: {kb_data.get('name')}")
            logger.info(f"Core Language: {kb_data.get('coreLanguage')}")
            logger.info(f"Published: {kb_data.get('published')}")
            logger.info(f"Content Search Enabled: {kb_data.get('contentSearchEnabled')}")
            logger.info(f"FAQ Count: {kb_data.get('faqCount')}")
            logger.info(f"Article Count: {kb_data.get('articleCount')}")
            
            # Check for any special configuration
            if 'settings' in kb_data:
                logger.info(f"Settings: {kb_data['settings']}")
            
            return kb_data
        else:
            logger.error(f"Failed to get KB details. Status: {response.status_code}")
            return None
            
    except Exception as e:
        logger.error(f"Error getting KB details: {e}")
        return None

def try_alternative_creation_method(access_token, environment, knowledge_base_id):
    """Try creating articles using alternative methods"""
    
    # Method 1: Try with language specification
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    test_cases = [
        {
            'name': 'FAQ with language specification',
            'data': {
                'type': 'Faq',
                'title': 'Language Test FAQ',
                'language': 'en-US',
                'faq': {
                    'question': 'Language Test FAQ',
                    'answer': 'This is a test with explicit language specification.'
                }
            }
        },
        {
            'name': 'FAQ with minimal structure',
            'data': {
                'title': 'Minimal FAQ Test',
                'type': 'Faq',
                'faq': {
                    'answer': 'Just the essential content here.'
                }
            }
        },
        {
            'name': 'Article with language',
            'data': {
                'type': 'Article',
                'title': 'Language Test Article',
                'language': 'en-US',
                'article': {
                    'body': 'This is an article with language specification.'
                }
            }
        }
    ]
    
    for test_case in test_cases:
        logger.info(f"\nTesting: {test_case['name']}")
        
        try:
            response = requests.post(url, headers=headers, json=test_case['data'])
            
            if response.status_code == 200:
                response_data = response.json()
                logger.info(f"✅ Created: {response_data.get('id')}")
            else:
                logger.error(f"❌ Failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"❌ Error: {e}")

def try_document_variations_api(access_token, environment, knowledge_base_id):
    """Try using the document variations API instead"""
    
    # First create a basic document
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Create basic document
    basic_doc = {
        'title': 'Variation Test Document',
        'type': 'Faq'
    }
    
    try:
        response = requests.post(url, headers=headers, json=basic_doc)
        
        if response.status_code == 200:
            doc_data = response.json()
            doc_id = doc_data.get('id')
            logger.info(f"Created basic document: {doc_id}")
            
            # Now try to add content via variations
            variations_url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{doc_id}/variations"
            
            variation_data = {
                'language': 'en-US',
                'body': {
                    'faq': {
                        'question': 'Variation Test Document',
                        'answer': 'This content is added via the variations API.'
                    }
                }
            }
            
            logger.info("Adding content via variations API...")
            var_response = requests.post(variations_url, headers=headers, json=variation_data)
            
            if var_response.status_code == 200:
                logger.info("✅ Variation created successfully")
                logger.info(f"Response: {var_response.json()}")
            else:
                logger.error(f"❌ Variation failed: {var_response.status_code} - {var_response.text}")
        else:
            logger.error(f"Failed to create basic document: {response.status_code} - {response.text}")
            
    except Exception as e:
        logger.error(f"Error with variations API: {e}")

def check_api_permissions(access_token, environment):
    """Check what permissions our API client has"""
    
    # Try to get user info to see permissions
    url = f"https://api.{environment}/api/v2/users/me"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            user_data = response.json()
            logger.info("API Client User Info:")
            logger.info(f"Name: {user_data.get('name', 'N/A')}")
            logger.info(f"Email: {user_data.get('email', 'N/A')}")
            
            # Check roles if available
            if 'roles' in user_data:
                logger.info("Roles:")
                for role in user_data['roles']:
                    logger.info(f"  - {role.get('name', 'Unknown')}")
        else:
            logger.error(f"Cannot get user info: {response.status_code}")
            
    except Exception as e:
        logger.error(f"Error checking permissions: {e}")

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
        
        # Check API permissions
        logger.info("\n" + "="*50)
        logger.info("CHECKING API PERMISSIONS")
        logger.info("="*50)
        check_api_permissions(access_token, config['genesys_cloud']['environment'])
        
        # Get knowledge base details
        logger.info("\n" + "="*50)
        logger.info("KNOWLEDGE BASE ANALYSIS")
        logger.info("="*50)
        kb_details = get_knowledge_base_details(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Try alternative creation methods
        logger.info("\n" + "="*50)
        logger.info("ALTERNATIVE CREATION METHODS")
        logger.info("="*50)
        try_alternative_creation_method(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Try variations API
        logger.info("\n" + "="*50)
        logger.info("DOCUMENT VARIATIONS API")
        logger.info("="*50)
        try_document_variations_api(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        logger.info("\n" + "="*60)
        logger.info("INVESTIGATION COMPLETE")
        logger.info("Please check the new test articles in Genesys Cloud")
        logger.info("and report which method (if any) actually stores content.")
        logger.info("="*60)
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()