#!/usr/bin/env python3
"""
Focus on Article-type documents with different content structures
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

def test_article_structures(access_token, environment, knowledge_base_id):
    """Test different Article structures"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    test_content = "This is comprehensive test content that should be stored and visible in the knowledge base. It contains multiple sentences and paragraphs to ensure we have substantial content to verify. This is the second paragraph with additional information."
    
    test_cases = [
        {
            'name': 'Article with title and body',
            'data': {
                'type': 'Article',
                'title': 'Article Test 1 - Title and Body',
                'article': {
                    'title': 'Article Test 1 - Title and Body',
                    'body': test_content
                }
            }
        },
        {
            'name': 'Article with body only',
            'data': {
                'type': 'Article',
                'title': 'Article Test 2 - Body Only',
                'article': {
                    'body': test_content
                }
            }
        },
        {
            'name': 'Article with HTML content',
            'data': {
                'type': 'Article',
                'title': 'Article Test 3 - HTML Content',
                'article': {
                    'title': 'Article Test 3 - HTML Content',
                    'body': f'<p>{test_content}</p><p>This is HTML formatted content with proper tags.</p>'
                }
            }
        },
        {
            'name': 'Article with language and external URL',
            'data': {
                'type': 'Article',
                'title': 'Article Test 4 - Complete',
                'language': 'en-US',
                'article': {
                    'title': 'Article Test 4 - Complete',
                    'body': test_content
                },
                'externalUrl': 'https://example.com/test4'
            }
        },
        {
            'name': 'Article with content field instead of body',
            'data': {
                'type': 'Article',
                'title': 'Article Test 5 - Content Field',
                'article': {
                    'title': 'Article Test 5 - Content Field',
                    'content': test_content
                }
            }
        }
    ]
    
    created_articles = []
    
    for test_case in test_cases:
        logger.info(f"\n{'='*50}")
        logger.info(f"Testing: {test_case['name']}")
        logger.info(f"{'='*50}")
        
        try:
            logger.info(f"Sending data: {json.dumps(test_case['data'], indent=2)}")
            
            response = requests.post(url, headers=headers, json=test_case['data'])
            
            logger.info(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                response_data = response.json()
                article_id = response_data.get('id')
                logger.info(f"✅ SUCCESS! Article created with ID: {article_id}")
                
                created_articles.append({
                    'id': article_id,
                    'name': test_case['name'],
                    'title': test_case['data']['title']
                })
                
                # Try to immediately retrieve the article to see if content is there
                logger.info("Attempting immediate retrieval...")
                retrieve_article_content(access_token, environment, knowledge_base_id, article_id)
                
            else:
                logger.error(f"❌ FAILED! Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
        except Exception as e:
            logger.error(f"❌ ERROR: {e}")
    
    return created_articles

def retrieve_article_content(access_token, environment, knowledge_base_id, article_id):
    """Try to retrieve article content immediately after creation"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try different expand parameters
    expand_options = ['article', 'faq', 'article,faq', '']
    
    for expand in expand_options:
        params = {'expand': expand} if expand else {}
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                article_data = response.json()
                logger.info(f"Retrieved with expand='{expand}': SUCCESS")
                
                # Check for content
                if 'article' in article_data:
                    article_content = article_data['article']
                    body = article_content.get('body', '')
                    content = article_content.get('content', '')
                    
                    if body:
                        logger.info(f"✅ BODY FOUND: {len(body)} chars - {body[:100]}...")
                        return True
                    elif content:
                        logger.info(f"✅ CONTENT FOUND: {len(content)} chars - {content[:100]}...")
                        return True
                    else:
                        logger.info("⚠️  Article section exists but no body/content")
                else:
                    logger.info("⚠️  No article section in response")
                    logger.info(f"Available fields: {list(article_data.keys())}")
                
                break  # Found the article, no need to try other expand options
                
            elif response.status_code == 404:
                logger.info(f"Article not found with expand='{expand}'")
            else:
                logger.info(f"Error {response.status_code} with expand='{expand}'")
                
        except Exception as e:
            logger.info(f"Exception with expand='{expand}': {e}")
    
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
        
        # Test Article structures
        created_articles = test_article_structures(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        logger.info(f"\n{'='*60}")
        logger.info("SUMMARY OF CREATED ARTICLES:")
        logger.info(f"{'='*60}")
        
        for article in created_articles:
            logger.info(f"- {article['name']}")
            logger.info(f"  ID: {article['id']}")
            logger.info(f"  Title: {article['title']}")
            logger.info("")
        
        logger.info("Please check these articles in Genesys Cloud to see which")
        logger.info("format actually stores and displays content properly.")
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()