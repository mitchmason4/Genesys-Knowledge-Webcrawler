#!/usr/bin/env python3
"""
Test the automated import with a small sample
"""

import json
import logging
from automated_knowledge_importer import GenesysKnowledgeImporter

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_with_sample_articles():
    """Test import with a few sample articles"""
    
    # Load config
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.error("config.json not found")
        return False
    
    # Create sample articles for testing
    test_articles = [
        {
            'title': 'Automated Import Test 1',
            'content': 'This is the first test article using the automated import system. It should contain this content and be visible after successful import. The content includes multiple sentences to ensure proper formatting and storage.',
            'url': 'https://example.com/auto-test-1'
        },
        {
            'title': 'Automated Import Test 2',
            'content': 'This is the second test article demonstrating that the automated import process works correctly with multiple articles. It contains substantial content to verify that the full text is preserved during the import process.',
            'url': 'https://example.com/auto-test-2'
        }
    ]
    
    # Initialize importer
    importer = GenesysKnowledgeImporter(
        client_id=config['genesys_cloud']['client_id'],
        client_secret=config['genesys_cloud']['client_secret'],
        environment=config['genesys_cloud']['environment'],
        knowledge_base_id=config['genesys_cloud']['knowledge_base_id']
    )
    
    logger.info("🧪 Testing automated import with sample articles...")
    
    # Run import
    success = importer.import_articles(test_articles)
    
    if success:
        logger.info("\n✅ TEST SUCCESSFUL!")
        logger.info("Check your Genesys Cloud knowledge base for:")
        logger.info("- Automated Import Test 1")
        logger.info("- Automated Import Test 2")
        logger.info("\nIf these articles contain content, the system is working!")
        logger.info("You can now run the full import with all your articles.")
    else:
        logger.error("\n❌ TEST FAILED!")
        logger.error("Check the error messages above.")
        logger.error("You may need to update your OAuth client permissions.")
    
    return success

if __name__ == "__main__":
    success = test_with_sample_articles()
    exit(0 if success else 1)