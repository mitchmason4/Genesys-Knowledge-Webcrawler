#!/usr/bin/env python3
"""
Script to check what articles exist in the knowledge base and their content
"""

import requests
import json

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

def get_knowledge_articles(access_token, environment, kb_id):
    """Get all articles from a knowledge base"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{kb_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try to get all articles regardless of state
    params = {}
    
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    
    return response.json()

def get_article_details(access_token, environment, kb_id, article_id):
    """Get detailed information about a specific article"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{kb_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    return response.json()

def main():
    # Your credentials
    client_id = "965b7794-4f51-4cce-93e4-bdbee5b43d6d"
    client_secret = "FoQJ6-1yLpx5XGDc4hNIw7l6v2LKyxoehSqFbaDt-ho"
    environment = "mypurecloud.com"
    kb_id = "45bcca2b-2d16-4e8b-ba3e-982083def51e"  # JE Test KB
    
    try:
        print("Authenticating with Genesys Cloud...")
        access_token = authenticate(client_id, client_secret, environment)
        print("✅ Authentication successful!")
        
        print(f"\nFetching articles from knowledge base: {kb_id}")
        articles_data = get_knowledge_articles(access_token, environment, kb_id)
        
        articles = articles_data.get('entities', [])
        print(f"Found {len(articles)} articles in the knowledge base")
        print("-" * 80)
        
        # Show first few articles with details
        for i, article in enumerate(articles[:5]):  # Show first 5 articles
            print(f"\nArticle {i+1}:")
            print(f"Title: {article.get('title', 'N/A')}")
            print(f"ID: {article.get('id', 'N/A')}")
            print(f"State: {article.get('state', 'N/A')}")
            print(f"Type: {article.get('type', 'N/A')}")
            
            # Get detailed info
            try:
                details = get_article_details(access_token, environment, kb_id, article['id'])
                
                if 'faq' in details:
                    faq = details['faq']
                    print(f"Question: {faq.get('question', 'N/A')[:100]}...")
                    answer = faq.get('answer', 'N/A')
                    print(f"Answer length: {len(answer)} characters")
                    print(f"Answer preview: {answer[:200]}...")
                else:
                    print("No FAQ content found")
                    
            except Exception as e:
                print(f"Error getting details: {e}")
            
            print("-" * 40)
        
        if len(articles) > 5:
            print(f"\n... and {len(articles) - 5} more articles")
            
        # Check if any articles have the titles we expect
        shopify_articles = [a for a in articles if 'Shopify' in a.get('title', '')]
        coffee_articles = [a for a in articles if 'KOPPEE' in a.get('title', '')]
        
        print(f"\nFound {len(shopify_articles)} Shopify articles")
        print(f"Found {len(coffee_articles)} Coffee shop articles")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response'):
            try:
                error_details = e.response.json()
                print(f"Details: {json.dumps(error_details, indent=2)}")
            except:
                print(f"Response text: {e.response.text}")

if __name__ == "__main__":
    main()