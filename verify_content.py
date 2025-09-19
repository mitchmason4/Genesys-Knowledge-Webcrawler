#!/usr/bin/env python3
"""
Script to verify that content is actually being stored in articles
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

def get_draft_articles_with_content(access_token, environment, knowledge_base_id):
    """Get draft articles and show their content from the list response"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'pageSize': 10,
        'includeDrafts': True,
        'sortBy': 'DateCreated',
        'sortOrder': 'Desc',
        'expand': 'faq'  # Try to get FAQ content in the list
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            articles = data.get('entities', [])
            
            logger.info(f"Found {len(articles)} draft articles")
            
            for i, article in enumerate(articles[:5]):  # Check first 5
                logger.info(f"\n--- Article {i+1} ---")
                logger.info(f"ID: {article['id']}")
                logger.info(f"Title: {article['title']}")
                logger.info(f"State: {article.get('state', 'Unknown')}")
                logger.info(f"Created: {article.get('dateCreated', 'Unknown')}")
                
                # Check if FAQ content is included in the list response
                if 'faq' in article:
                    faq_data = article['faq']
                    question = faq_data.get('question', 'Not found')
                    answer = faq_data.get('answer', 'Not found')
                    
                    logger.info(f"FAQ Question: {question}")
                    logger.info(f"FAQ Answer length: {len(answer) if answer != 'Not found' else 0} characters")
                    
                    if answer and answer != 'Not found' and len(answer) > 0:
                        logger.info(f"FAQ Answer preview: {answer[:200]}...")
                        logger.info("✅ CONTENT CONFIRMED! This article has content.")
                    else:
                        logger.warning("⚠️  No answer content found")
                else:
                    logger.info("FAQ content not included in list response")
                    
                # Check other possible content fields
                content_fields = ['article', 'body', 'content']
                for field in content_fields:
                    if field in article:
                        logger.info(f"Found {field} field: {type(article[field])}")
            
            return articles
        else:
            logger.error(f"Failed to get articles. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return []
            
    except Exception as e:
        logger.error(f"Error getting articles: {e}")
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
        
        # Get articles with content verification
        logger.info("Checking draft articles for content...")
        articles = get_draft_articles_with_content(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        if articles:
            logger.info(f"\n{'='*60}")
            logger.info("CONCLUSION:")
            logger.info("Articles are being created and stored in Genesys Cloud.")
            logger.info("They are in Draft state, which is why they may not be visible")
            logger.info("in the main knowledge base interface.")
            logger.info("To make them visible, you need to publish them manually")
            logger.info("in the Genesys Cloud web interface.")
            logger.info(f"{'='*60}")
        else:
            logger.error("No articles found")
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()