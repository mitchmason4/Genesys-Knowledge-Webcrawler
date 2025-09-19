#!/usr/bin/env python3
"""
Test the updated crawler with automatic publishing
"""

import json
import sys
import os

# Add the current directory to the path so we can import the crawler
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from genesys_web_crawler import WebCrawler, ContentChunker, GenesysCloudAPI

def test_single_article():
    """Test creating and publishing a single article"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Initialize API
    api = GenesysCloudAPI(
        client_id=config['genesys_cloud']['client_id'],
        client_secret=config['genesys_cloud']['client_secret'],
        environment=config['genesys_cloud']['environment'],
        knowledge_base_id=config['genesys_cloud']['knowledge_base_id']
    )
    
    # Create a test article
    from genesys_web_crawler import KnowledgeArticle
    
    test_article = KnowledgeArticle(
        title="Test Published Article - Content Check",
        content="This is a test article that should be automatically published. The content should be accessible immediately after creation and publishing. This is a longer piece of content to test that the full text is preserved.",
        url="https://example.com/test-published"
    )
    
    print("Creating and publishing test article...")
    success = api.create_knowledge_article(test_article)
    
    if success:
        print("✅ Article created and published successfully!")
        print("You should now be able to see this article with content in Genesys Cloud.")
    else:
        print("❌ Failed to create article")

if __name__ == "__main__":
    test_single_article()