#!/usr/bin/env python3
"""
Test different article creation approaches to find one that actually stores content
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

def test_article_creation_methods(access_token, environment, knowledge_base_id):
    """Test different ways to create articles with content"""
    
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    test_content = "This is test content that should be stored and visible. It contains multiple sentences to ensure we have substantial content to verify."
    
    # Test different article structures
    test_cases = [
        {
            'name': 'FAQ with question/answer',
            'data': {
                'type': 'Faq',
                'title': 'Test FAQ Article',
                'faq': {
                    'question': 'Test FAQ Article',
                    'answer': test_content
                },
                'externalUrl': 'https://example.com/test1'
            }
        },
        {
            'name': 'Article with body',
            'data': {
                'type': 'Article',
                'title': 'Test Article with Body',
                'article': {
                    'title': 'Test Article with Body',
                    'body': test_content
                },
                'externalUrl': 'https://example.com/test2'
            }
        },
        {
            'name': 'FAQ with alternatives',
            'data': {
                'type': 'Faq',
                'title': 'Test FAQ with Alternatives',
                'faq': {
                    'question': 'Test FAQ with Alternatives',
                    'answer': test_content,
                    'alternatives': [
                        {
                            'phrase': 'Alternative question 1'
                        }
                    ]
                },
                'externalUrl': 'https://example.com/test3'
            }
        },
        {
            'name': 'Simple FAQ structure',
            'data': {
                'title': 'Simple FAQ Test',
                'type': 'Faq',
                'faq': {
                    'question': 'What is this test about?',
                    'answer': test_content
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
                logger.info(f"Response: {json.dumps(response_data, indent=2)}")
                
                created_articles.append({
                    'id': article_id,
                    'name': test_case['name'],
                    'type': test_case['data']['type']
                })
            else:
                logger.error(f"❌ FAILED! Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
        except Exception as e:
            logger.error(f"❌ ERROR: {e}")
    
    return created_articles

def check_article_in_genesys_ui(created_articles):
    """Instructions for checking articles in Genesys UI"""
    
    logger.info(f"\n{'='*60}")
    logger.info("NEXT STEPS - Manual Verification in Genesys Cloud UI:")
    logger.info(f"{'='*60}")
    
    for article in created_articles:
        logger.info(f"Article: {article['name']}")
        logger.info(f"  ID: {article['id']}")
        logger.info(f"  Type: {article['type']}")
        logger.info("")
    
    logger.info("Please check these articles in the Genesys Cloud web interface:")
    logger.info("1. Log into Genesys Cloud")
    logger.info("2. Go to Admin → Knowledge → Knowledge Bases")
    logger.info("3. Select your knowledge base")
    logger.info("4. Look for the test articles created above")
    logger.info("5. Try to edit each one to see if content is present")
    logger.info("6. Report back which article type (if any) contains the content")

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
        
        # Test different article creation methods
        created_articles = test_article_creation_methods(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Provide instructions for manual verification
        check_article_in_genesys_ui(created_articles)
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()