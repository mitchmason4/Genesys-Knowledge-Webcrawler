#!/usr/bin/env python3
"""
Script to retrieve a specific article and check its content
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

def get_article(access_token, environment, knowledge_base_id, article_id):
    """Retrieve a specific article by ID"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, headers=headers)
        
        logger.info(f"Response status code: {response.status_code}")
        
        if response.status_code == 200:
            article_data = response.json()
            logger.info(f"Article retrieved successfully!")
            logger.info(f"Full article data: {json.dumps(article_data, indent=2)}")
            
            # Check for FAQ content
            if 'faq' in article_data:
                faq_data = article_data['faq']
                logger.info(f"FAQ Question: {faq_data.get('question', 'Not found')}")
                logger.info(f"FAQ Answer: {faq_data.get('answer', 'Not found')}")
                
                if faq_data.get('answer'):
                    logger.info("✅ Content found in article!")
                else:
                    logger.warning("⚠️  No answer content found")
            else:
                logger.warning("⚠️  No FAQ section found in article")
            
            return article_data
        else:
            logger.error(f"Failed to retrieve article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error retrieving article: {e}")
        return None

def list_recent_articles(access_token, environment, knowledge_base_id):
    """List recent articles to find test articles"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'pageSize': 10,
        'sortBy': 'DateCreated',
        'sortOrder': 'Desc'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            articles = data.get('entities', [])
            
            logger.info(f"Found {len(articles)} recent articles:")
            for article in articles:
                logger.info(f"- ID: {article['id']}, Title: {article['title']}, State: {article.get('state', 'Unknown')}")
            
            return articles
        else:
            logger.error(f"Failed to list articles. Status: {response.status_code}")
            return []
            
    except Exception as e:
        logger.error(f"Error listing articles: {e}")
        return []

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
        
        # List recent articles first
        logger.info("Listing recent articles...")
        articles = list_recent_articles(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Get the most recent article (should be our test article)
        if articles:
            test_article_id = articles[0]['id']
            logger.info(f"Retrieving article: {test_article_id}")
            
            article_data = get_article(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                test_article_id
            )
        else:
            logger.error("No articles found")
            
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()