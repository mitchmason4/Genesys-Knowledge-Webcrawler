#!/usr/bin/env python3
"""
Upload HP articles using the working direct creation method
"""

import json
import requests
import logging
import time
import sys
import os

# Add the current directory to the path so we can import the crawler
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from genesys_web_crawler import GenesysCloudAPI, KnowledgeArticle

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_and_fix_articles():
    """Load articles and fix any JSON issues"""
    
    try:
        with open('knowledge_articles.json', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Try to parse as JSON
        try:
            articles = json.loads(content)
            logger.info(f"✅ Loaded {len(articles)} articles successfully")
            return articles
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parsing error: {e}")
            logger.info("Attempting to fix JSON formatting...")
            
            # Try to fix common JSON issues
            fixed_content = content
            
            # Fix common issues
            fixed_content = fixed_content.replace('d PCs', '"d PCs"')
            fixed_content = fixed_content.replace('": //www.hp.com', '": "https://www.hp.com')
            
            # Try parsing again
            try:
                articles = json.loads(fixed_content)
                logger.info(f"✅ Fixed and loaded {len(articles)} articles")
                return articles
            except json.JSONDecodeError as e2:
                logger.error(f"Could not fix JSON: {e2}")
                return None
                
    except FileNotFoundError:
        logger.error("knowledge_articles.json not found")
        return None

def upload_articles_direct():
    """Upload articles using the direct creation method that works"""
    
    # Load config
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("config.json not found")
        return False
    
    # Load articles
    articles = load_and_fix_articles()
    if not articles:
        return False
    
    # Initialize API
    api = GenesysCloudAPI(
        client_id=config['genesys_cloud']['client_id'],
        client_secret=config['genesys_cloud']['client_secret'],
        environment=config['genesys_cloud']['environment'],
        knowledge_base_id=config['genesys_cloud']['knowledge_base_id']
    )
    
    logger.info(f"🚀 Starting upload of {len(articles)} HP articles")
    
    successful_uploads = 0
    failed_uploads = 0
    
    for i, article_data in enumerate(articles):
        try:
            # Create KnowledgeArticle object
            article = KnowledgeArticle(
                title=article_data.get('title', f'Article {i+1}'),
                content=article_data.get('content', ''),
                url=article_data.get('url', '')
            )
            
            # Upload article
            if api.create_knowledge_article(article):
                successful_uploads += 1
                logger.info(f"✅ Uploaded: {article.title[:50]}...")
            else:
                failed_uploads += 1
                logger.error(f"❌ Failed: {article.title[:50]}...")
            
            # Rate limiting
            time.sleep(0.5)
            
        except Exception as e:
            failed_uploads += 1
            logger.error(f"Error uploading article {i+1}: {e}")
    
    logger.info(f"\n📊 Upload Summary:")
    logger.info(f"✅ Successful: {successful_uploads}")
    logger.info(f"❌ Failed: {failed_uploads}")
    logger.info(f"📈 Success Rate: {successful_uploads/(successful_uploads+failed_uploads)*100:.1f}%")
    
    if successful_uploads > 0:
        logger.info(f"\n🎉 SUCCESS! {successful_uploads} HP articles uploaded to Genesys Cloud!")
        logger.info("Note: Articles are created in Draft state.")
        logger.info("You can manually publish them in the Genesys Cloud interface.")
        return True
    else:
        logger.error("❌ No articles were uploaded successfully")
        return False

if __name__ == "__main__":
    success = upload_articles_direct()
    exit(0 if success else 1)