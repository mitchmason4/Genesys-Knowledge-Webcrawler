#!/usr/bin/env python3
"""
Debug script to check what content is being sent to Genesys Cloud API
"""

import json
import sys

def analyze_content():
    """Analyze the content in knowledge_articles.json"""
    
    try:
        with open('knowledge_articles.json', 'r', encoding='utf-8') as f:
            articles = json.load(f)
        
        print(f"Found {len(articles)} articles")
        print("=" * 50)
        
        for i, article in enumerate(articles[:3]):  # Check first 3 articles
            print(f"\nArticle {i+1}:")
            print(f"Title: {article['title']}")
            print(f"URL: {article['url']}")
            print(f"Content length: {len(article['content'])} characters")
            print(f"Content preview (first 200 chars):")
            print(f"'{article['content'][:200]}...'")
            print(f"Content type: {type(article['content'])}")
            
            # Check for empty or whitespace-only content
            if not article['content'].strip():
                print("⚠️  WARNING: Content is empty or whitespace only!")
            
            # Check for HTML entities
            if '&amp;' in article['content'] or '&lt;' in article['content']:
                print("⚠️  WARNING: Content contains HTML entities")
            
            print("-" * 30)
    
    except FileNotFoundError:
        print("Error: knowledge_articles.json not found")
        return False
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in knowledge_articles.json: {e}")
        return False
    
    return True

def simulate_api_payload():
    """Simulate what would be sent to Genesys Cloud API"""
    
    try:
        with open('knowledge_articles.json', 'r', encoding='utf-8') as f:
            articles = json.load(f)
        
        # Take first article as example
        article = articles[0]
        
        # Clean title (same logic as in main script)
        clean_title = article['title']
        invalid_chars = ['~', '`', '^', '*', '=', '|', '<', '>']
        for char in invalid_chars:
            clean_title = clean_title.replace(char, '-')
        
        # Prepare article data (same as in main script)
        article_data = {
            'type': 'Faq',
            'title': clean_title,
            'faq': {
                'question': clean_title,
                'answer': article['content']
            },
            'externalUrl': article['url']
        }
        
        print("\nSimulated API Payload:")
        print("=" * 50)
        print(f"Type: {article_data['type']}")
        print(f"Title: {article_data['title']}")
        print(f"Question: {article_data['faq']['question']}")
        print(f"Answer length: {len(article_data['faq']['answer'])} characters")
        print(f"Answer preview: '{article_data['faq']['answer'][:200]}...'")
        print(f"External URL: {article_data['externalUrl']}")
        
        # Check if answer is empty
        if not article_data['faq']['answer'].strip():
            print("🚨 CRITICAL: Answer field is empty!")
        else:
            print("✅ Answer field contains content")
        
        return article_data
        
    except Exception as e:
        print(f"Error simulating API payload: {e}")
        return None

if __name__ == "__main__":
    print("Content Analysis Debug Script")
    print("=" * 50)
    
    if analyze_content():
        simulate_api_payload()