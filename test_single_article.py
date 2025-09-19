#!/usr/bin/env python3
"""
Test script to create a single article and inspect the full API response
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

def create_test_article(access_token, environment, knowledge_base_id):
    """Create a simple test article with known content"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Simple test article with clear content
    article_data = {
        'type': 'Faq',
        'title': 'Test Article - Content Check',
        'faq': {
            'question': 'Test Article - Content Check',
            'answer': 'This is a test article to verify that content is being properly stored in Genesys Cloud. The content should be visible when viewing the article. This is paragraph 1.\n\nThis is paragraph 2 with some additional text to make sure longer content works properly.'
        },
        'externalUrl': 'https://example.com/test'
    }
    
    logger.info("Creating test article...")
    logger.info(f"Article data: {json.dumps(article_data, indent=2)}")
    
    try:
        response = requests.post(url, headers=headers, json=article_data)
        
        logger.info(f"Response status code: {response.status_code}")
        logger.info(f"Response headers: {dict(response.headers)}")
        
        if response.status_code == 200 or response.status_code == 201:
            response_data = response.json()
            logger.info(f"SUCCESS! Full response: {json.dumps(response_data, indent=2)}")
            
            # Check if the response contains the content we sent
            if 'faq' in response_data and 'answer' in response_data['faq']:
                returned_content = response_data['faq']['answer']
                logger.info(f"Returned content length: {len(returned_content)}")
                logger.info(f"Returned content: {returned_content}")
                
                if returned_content == article_data['faq']['answer']:
                    logger.info("✅ Content matches what we sent!")
                else:
                    logger.warning("⚠️  Content doesn't match what we sent")
            else:
                logger.warning("⚠️  No content found in response")
            
            return response_data
        else:
            logger.error(f"Failed to create article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating article: {e}")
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
        
        # Create test article
        result = create_test_article(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        if result:
            logger.info(f"Test article created with ID: {result.get('id', 'Unknown')}")
        else:
            logger.error("Failed to create test article")
            
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()