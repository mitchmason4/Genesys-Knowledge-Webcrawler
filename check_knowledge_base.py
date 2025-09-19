#!/usr/bin/env python3
"""
Script to check the knowledge base status and articles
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

def get_knowledge_base_info(access_token, environment, knowledge_base_id):
    """Get information about the knowledge base"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            kb_data = response.json()
            logger.info(f"Knowledge Base Info: {json.dumps(kb_data, indent=2)}")
            return kb_data
        else:
            logger.error(f"Failed to get KB info. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Error getting KB info: {e}")
        return None

def list_all_articles(access_token, environment, knowledge_base_id):
    """List all articles with different parameters"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try different parameter combinations
    param_sets = [
        {},  # No parameters
        {'pageSize': 100},  # Just page size
        {'pageSize': 100, 'includeDrafts': True},  # Include drafts
        {'pageSize': 100, 'state': 'Draft'},  # Only drafts
        {'pageSize': 100, 'state': 'Published'},  # Only published
    ]
    
    for i, params in enumerate(param_sets):
        logger.info(f"Trying parameter set {i+1}: {params}")
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                articles = data.get('entities', [])
                total = data.get('total', 0)
                
                logger.info(f"Found {len(articles)} articles (total: {total})")
                
                if articles:
                    for article in articles[:5]:  # Show first 5
                        logger.info(f"- ID: {article['id']}")
                        logger.info(f"  Title: {article['title']}")
                        logger.info(f"  State: {article.get('state', 'Unknown')}")
                        logger.info(f"  Visible: {article.get('visible', 'Unknown')}")
                        logger.info(f"  Created: {article.get('dateCreated', 'Unknown')}")
                        logger.info("")
                    
                    return articles
                else:
                    logger.info("No articles found with these parameters")
            else:
                logger.error(f"Failed to list articles. Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
        except Exception as e:
            logger.error(f"Error listing articles: {e}")
    
    return []

def search_articles(access_token, environment, knowledge_base_id):
    """Search for articles using the search endpoint"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/search"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    search_data = {
        'query': '*',  # Search for everything
        'pageSize': 100
    }
    
    try:
        response = requests.post(url, headers=headers, json=search_data)
        
        if response.status_code == 200:
            data = response.json()
            results = data.get('results', [])
            
            logger.info(f"Search found {len(results)} articles")
            
            for result in results[:5]:  # Show first 5
                document = result.get('document', {})
                logger.info(f"- ID: {document.get('id', 'Unknown')}")
                logger.info(f"  Title: {document.get('title', 'Unknown')}")
                logger.info(f"  State: {document.get('state', 'Unknown')}")
                logger.info("")
            
            return results
        else:
            logger.error(f"Search failed. Status: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return []
            
    except Exception as e:
        logger.error(f"Error searching articles: {e}")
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
        
        # Get knowledge base info
        logger.info("Getting knowledge base information...")
        kb_info = get_knowledge_base_info(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # List articles with different approaches
        logger.info("Listing articles...")
        articles = list_all_articles(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Try search approach
        logger.info("Searching for articles...")
        search_results = search_articles(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()