#!/usr/bin/env python3
"""
Test script to try different article formats in Genesys Cloud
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

def create_article_format(access_token, environment, knowledge_base_id, article_type, title, content):
    """Create an article with specified format"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    if article_type == "Article":
        article_data = {
            'type': 'Article',
            'title': title,
            'article': {
                'title': title,
                'body': content
            },
            'externalUrl': 'https://example.com/test'
        }
    elif article_type == "Faq":
        article_data = {
            'type': 'Faq',
            'title': title,
            'faq': {
                'question': title,
                'answer': content
            },
            'externalUrl': 'https://example.com/test'
        }
    else:
        logger.error(f"Unknown article type: {article_type}")
        return None
    
    logger.info(f"Creating {article_type} article: {title}")
    logger.info(f"Article data: {json.dumps(article_data, indent=2)}")
    
    try:
        response = requests.post(url, headers=headers, json=article_data)
        
        logger.info(f"Response status code: {response.status_code}")
        
        if response.status_code == 200 or response.status_code == 201:
            response_data = response.json()
            logger.info(f"SUCCESS! Article created with ID: {response_data.get('id', 'Unknown')}")
            logger.info(f"State: {response_data.get('state', 'Unknown')}")
            return response_data
        else:
            logger.error(f"Failed to create article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating article: {e}")
        return None

def get_article_content(access_token, environment, knowledge_base_id, article_id, article_type):
    """Retrieve article content"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    expand_param = 'article' if article_type == 'Article' else 'faq'
    params = {'expand': expand_param}
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            article_data = response.json()
            logger.info(f"Article retrieved successfully!")
            
            if article_type == 'Article' and 'article' in article_data:
                article_content = article_data['article']
                title = article_content.get('title', 'Not found')
                body = article_content.get('body', 'Not found')
                
                logger.info(f"Article Title: {title}")
                logger.info(f"Article Body length: {len(body) if body != 'Not found' else 0} characters")
                
                if body and body != 'Not found' and len(body) > 0:
                    logger.info(f"Article Body preview: {body[:200]}...")
                    logger.info("✅ CONTENT FOUND in Article format!")
                else:
                    logger.warning("⚠️  No body content found in Article")
                    
            elif article_type == 'Faq' and 'faq' in article_data:
                faq_content = article_data['faq']
                question = faq_content.get('question', 'Not found')
                answer = faq_content.get('answer', 'Not found')
                
                logger.info(f"FAQ Question: {question}")
                logger.info(f"FAQ Answer length: {len(answer) if answer != 'Not found' else 0} characters")
                
                if answer and answer != 'Not found' and len(answer) > 0:
                    logger.info(f"FAQ Answer preview: {answer[:200]}...")
                    logger.info("✅ CONTENT FOUND in FAQ format!")
                else:
                    logger.warning("⚠️  No answer content found in FAQ")
            else:
                logger.warning(f"⚠️  No {article_type.lower()} section found")
                logger.info(f"Available fields: {list(article_data.keys())}")
            
            return article_data
        else:
            logger.error(f"Failed to retrieve article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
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
        
        test_content = "This is a test article to verify content storage. This content should be visible when retrieving the article. Lorem ipsum dolor sit amet, consectetur adipiscing elit."
        
        # Test both article formats
        for article_type in ['Article', 'Faq']:
            logger.info(f"\n{'='*50}")
            logger.info(f"Testing {article_type} format")
            logger.info(f"{'='*50}")
            
            title = f"Test {article_type} - Content Verification"
            
            # Create article
            created_article = create_article_format(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                article_type,
                title,
                test_content
            )
            
            if created_article:
                article_id = created_article['id']
                
                # Wait a moment for the article to be processed
                import time
                time.sleep(2)
                
                # Try to retrieve the article content
                logger.info(f"Retrieving {article_type} content...")
                retrieved_article = get_article_content(
                    access_token,
                    config['genesys_cloud']['environment'],
                    config['genesys_cloud']['knowledge_base_id'],
                    article_id,
                    article_type
                )
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()