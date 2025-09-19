#!/usr/bin/env python3
"""
Script to publish a draft article to make it accessible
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

def get_draft_articles(access_token, environment, knowledge_base_id):
    """Get list of draft articles"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'pageSize': 10,
        'includeDrafts': True,
        'sortBy': 'DateCreated',
        'sortOrder': 'Desc'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            articles = data.get('entities', [])
            return articles
        else:
            logger.error(f"Failed to get articles. Status: {response.status_code}")
            return []
            
    except Exception as e:
        logger.error(f"Error getting articles: {e}")
        return []

def publish_article(access_token, environment, knowledge_base_id, article_id):
    """Publish a draft article"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Update the article to published state
    update_data = {
        'state': 'Published'
    }
    
    try:
        response = requests.patch(url, headers=headers, json=update_data)
        
        if response.status_code == 200:
            article_data = response.json()
            logger.info(f"Article published successfully!")
            logger.info(f"New state: {article_data.get('state', 'Unknown')}")
            return article_data
        else:
            logger.error(f"Failed to publish article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error publishing article: {e}")
        return None

def get_published_article(access_token, environment, knowledge_base_id, article_id):
    """Get a published article with content"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    params = {
        'expand': 'faq'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            article_data = response.json()
            logger.info(f"Published article retrieved successfully!")
            
            # Check for FAQ content
            if 'faq' in article_data:
                faq_data = article_data['faq']
                question = faq_data.get('question', 'Not found')
                answer = faq_data.get('answer', 'Not found')
                
                logger.info(f"FAQ Question: {question}")
                logger.info(f"FAQ Answer length: {len(answer) if answer != 'Not found' else 0} characters")
                
                if answer and answer != 'Not found' and len(answer) > 0:
                    logger.info(f"FAQ Answer preview: {answer[:200]}...")
                    logger.info("✅ CONTENT FOUND! The published article contains content.")
                else:
                    logger.warning("⚠️  No answer content found in published article")
            else:
                logger.warning("⚠️  No FAQ section found in published article")
            
            return article_data
        else:
            logger.error(f"Failed to get published article. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error getting published article: {e}")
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
        
        # Get draft articles
        logger.info("Getting draft articles...")
        articles = get_draft_articles(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        if articles:
            # Take the first test article
            test_article = None
            for article in articles:
                if "Test Article" in article['title']:
                    test_article = article
                    break
            
            if not test_article:
                test_article = articles[0]  # Take first article
            
            article_id = test_article['id']
            logger.info(f"Publishing article: {test_article['title']} (ID: {article_id})")
            
            # Publish the article
            published_article = publish_article(
                access_token,
                config['genesys_cloud']['environment'],
                config['genesys_cloud']['knowledge_base_id'],
                article_id
            )
            
            if published_article:
                # Now try to retrieve the published article with content
                logger.info("Retrieving published article with content...")
                article_with_content = get_published_article(
                    access_token,
                    config['genesys_cloud']['environment'],
                    config['genesys_cloud']['knowledge_base_id'],
                    article_id
                )
        else:
            logger.error("No draft articles found")
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()