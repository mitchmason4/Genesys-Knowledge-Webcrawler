#!/usr/bin/env python3
"""
Script to retrieve a draft article and check its content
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

def get_article_with_content(access_token, environment, knowledge_base_id, article_id):
    """Retrieve a specific article by ID with full content"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try with different parameters to get full content
    param_sets = [
        {},
        {'expand': 'faq'},
        {'expand': 'faq,alternatives'},
        {'includeContent': True},
    ]
    
    for params in param_sets:
        logger.info(f"Trying to retrieve article with params: {params}")
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                article_data = response.json()
                logger.info(f"Article retrieved successfully!")
                
                # Check for FAQ content
                if 'faq' in article_data:
                    faq_data = article_data['faq']
                    question = faq_data.get('question', 'Not found')
                    answer = faq_data.get('answer', 'Not found')
                    
                    logger.info(f"FAQ Question: {question}")
                    logger.info(f"FAQ Answer length: {len(answer) if answer != 'Not found' else 0} characters")
                    
                    if answer and answer != 'Not found':
                        logger.info(f"FAQ Answer preview: {answer[:200]}...")
                        logger.info("✅ CONTENT FOUND! The article contains the expected content.")
                        return article_data
                    else:
                        logger.warning("⚠️  No answer content found")
                else:
                    logger.warning("⚠️  No FAQ section found in article")
                    logger.info(f"Available fields: {list(article_data.keys())}")
                
            else:
                logger.error(f"Failed to retrieve article. Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
        except Exception as e:
            logger.error(f"Error retrieving article: {e}")
    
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
        
        # Test with the most recent test article
        test_article_id = "6c4ae761-c958-4d60-9ae9-89ee3e8387df"
        
        logger.info(f"Retrieving test article: {test_article_id}")
        article_data = get_article_with_content(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id'],
            test_article_id
        )
        
        if not article_data:
            # Try with one of the HP articles
            hp_article_id = "8fd8a8b8-3cbd-4274-966c-8685fd4e93c4"
            logger.info(f"Retrieving HP article: {hp_article_id}")
            article_data = get_article_with_content(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                hp_article_id
            )
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()