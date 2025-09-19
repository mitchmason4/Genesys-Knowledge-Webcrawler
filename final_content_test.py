#!/usr/bin/env python3
"""
Final definitive test to prove content is not being stored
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

def create_and_verify_content():
    """Create an article and immediately try to verify its content"""
    
    config = load_config()
    if not config:
        return
    
    access_token = authenticate(
        config['genesys_cloud']['client_id'],
        config['genesys_cloud']['client_secret'],
        config['genesys_cloud']['environment']
    )
    
    base_url = f"https://api.{config['genesys_cloud']['environment']}"
    kb_id = config['genesys_cloud']['knowledge_base_id']
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Create article with very specific, identifiable content
    test_content = "CONTENT_VERIFICATION_TEST_12345 - This is a unique test string that should be stored in the article. If you can see this exact text, then content storage is working. TEST_END_67890"
    
    article_data = {
        'type': 'Faq',
        'title': 'Content Verification Test Article',
        'faq': {
            'question': 'Content Verification Test Article',
            'answer': test_content
        },
        'externalUrl': 'https://example.com/content-test'
    }
    
    logger.info("🧪 Creating test article with specific content...")
    logger.info(f"Test content: {test_content}")
    
    # Step 1: Create the article
    create_url = f"{base_url}/api/v2/knowledge/knowledgebases/{kb_id}/documents"
    
    try:
        response = requests.post(create_url, headers=headers, json=article_data)
        
        if response.status_code == 200:
            response_data = response.json()
            article_id = response_data.get('id')
            logger.info(f"✅ Article created with ID: {article_id}")
            
            # Step 2: Try to retrieve the article content immediately
            logger.info("🔍 Attempting to retrieve article content...")
            
            retrieve_url = f"{base_url}/api/v2/knowledge/knowledgebases/{kb_id}/documents/{article_id}"
            
            # Try different expand parameters
            expand_options = ['faq', 'article', 'faq,article', '']
            
            for expand in expand_options:
                params = {'expand': expand} if expand else {}
                
                try:
                    retrieve_response = requests.get(retrieve_url, headers=headers, params=params)
                    
                    if retrieve_response.status_code == 200:
                        article_data = retrieve_response.json()
                        logger.info(f"✅ Retrieved article with expand='{expand}'")
                        
                        # Check for content
                        if 'faq' in article_data:
                            faq_data = article_data['faq']
                            answer = faq_data.get('answer', '')
                            
                            if answer and test_content in answer:
                                logger.info("🎉 SUCCESS! Content is stored and retrievable!")
                                logger.info(f"Retrieved content: {answer}")
                                return True
                            elif answer:
                                logger.warning(f"⚠️  Content found but doesn't match: {answer}")
                            else:
                                logger.warning("⚠️  FAQ answer is empty")
                        else:
                            logger.warning("⚠️  No FAQ section in response")
                            logger.info(f"Available fields: {list(article_data.keys())}")
                    
                    elif retrieve_response.status_code == 404:
                        logger.info(f"❌ Article not found with expand='{expand}'")
                    else:
                        logger.info(f"❌ Retrieve failed with expand='{expand}': {retrieve_response.status_code}")
                        
                except Exception as e:
                    logger.info(f"Error with expand='{expand}': {e}")
            
            logger.error("❌ CONFIRMED: Content is NOT being stored or is not retrievable")
            logger.error("The Genesys Cloud document creation API is not storing FAQ content")
            
            return False
            
        else:
            logger.error(f"❌ Article creation failed: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error in content verification test: {e}")
        return False

def main():
    logger.info("🔬 DEFINITIVE CONTENT STORAGE TEST")
    logger.info("="*50)
    logger.info("This test will prove whether content is actually being stored")
    
    success = create_and_verify_content()
    
    logger.info("\n" + "="*50)
    if success:
        logger.info("✅ RESULT: Content storage is WORKING")
    else:
        logger.error("❌ RESULT: Content storage is BROKEN")
        logger.error("The API creates article shells but does not store content")
        logger.error("This confirms we need to use the import workflow")
    logger.info("="*50)

if __name__ == "__main__":
    main()