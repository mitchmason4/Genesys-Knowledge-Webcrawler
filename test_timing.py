#!/usr/bin/env python3
"""
Test script to check if timing affects article retrieval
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

def create_test_article(access_token, environment, knowledge_base_id):
    """Create a test article"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    article_data = {
        'type': 'Faq',
        'title': 'Timing Test Article',
        'faq': {
            'question': 'Timing Test Article',
            'answer': 'This is a test to check if timing affects article retrieval. The content should be accessible after creation.'
        },
        'externalUrl': 'https://example.com/timing-test'
    }
    
    try:
        response = requests.post(url, headers=headers, json=article_data)
        
        if response.status_code == 200:
            response_data = response.json()
            article_id = response_data.get('id')
            logger.info(f"Article created successfully with ID: {article_id}")
            return article_id
        else:
            logger.error(f"Failed to create article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating article: {e}")
        return None

def try_retrieve_article(access_token, environment, knowledge_base_id, article_id, attempt):
    """Try to retrieve an article"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {'expand': 'faq'}
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        logger.info(f"Attempt {attempt}: Status {response.status_code}")
        
        if response.status_code == 200:
            article_data = response.json()
            logger.info("✅ SUCCESS! Article retrieved")
            
            if 'faq' in article_data:
                faq_data = article_data['faq']
                answer = faq_data.get('answer', '')
                logger.info(f"Content length: {len(answer)} characters")
                if answer:
                    logger.info(f"Content preview: {answer[:100]}...")
                    return True
            
        elif response.status_code == 404:
            logger.info("❌ Article not found (404)")
        else:
            logger.info(f"❌ Other error: {response.status_code}")
            
    except Exception as e:
        logger.error(f"Error retrieving article: {e}")
    
    return False

def check_in_list(access_token, environment, knowledge_base_id, article_id):
    """Check if article appears in the list"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'pageSize': 100,
        'includeDrafts': True
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            articles = data.get('entities', [])
            
            for article in articles:
                if article['id'] == article_id:
                    logger.info(f"✅ Article found in list: {article['title']}")
                    logger.info(f"   State: {article.get('state', 'Unknown')}")
                    logger.info(f"   Visible: {article.get('visible', 'Unknown')}")
                    return True
            
            logger.info("❌ Article not found in list")
            return False
        else:
            logger.error(f"Failed to get article list. Status: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"Error checking article list: {e}")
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
        
        # Create test article
        logger.info("Creating test article...")
        article_id = create_test_article(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        if not article_id:
            logger.error("Failed to create article")
            return
        
        # Try to retrieve the article multiple times with delays
        logger.info(f"\nTesting article retrieval with ID: {article_id}")
        logger.info("=" * 50)
        
        delays = [0, 2, 5, 10, 30, 60]  # seconds
        
        for i, delay in enumerate(delays):
            if delay > 0:
                logger.info(f"Waiting {delay} seconds...")
                time.sleep(delay)
            
            success = try_retrieve_article(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                article_id,
                i + 1
            )
            
            if success:
                logger.info("Article retrieval successful!")
                break
        
        # Check if article appears in list
        logger.info("\nChecking if article appears in list...")
        check_in_list(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id'],
            article_id
        )
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()