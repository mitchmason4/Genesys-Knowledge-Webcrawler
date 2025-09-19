#!/usr/bin/env python3
"""
Test script to upload a single article with detailed logging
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

def create_test_article(access_token, environment, kb_id):
    """Create a test article with known content"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{kb_id}/documents"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Test article with simple, known content
    article_data = {
        'type': 'Faq',
        'title': 'Test Article - Content Check',
        'faq': {
            'question': 'Test Article - Content Check',
            'answer': 'This is a test article to verify that content is being properly stored in Genesys Cloud. The answer should contain this exact text when viewed in the knowledge base.'
        },
        'externalUrl': 'https://example.com/test'
    }
    
    print("Creating test article...")
    print(f"Article data: {json.dumps(article_data, indent=2)}")
    
    response = requests.post(url, headers=headers, json=article_data)
    print(f"Response status: {response.status_code}")
    print(f"Response headers: {dict(response.headers)}")
    
    if response.status_code == 200:
        response_data = response.json()
        print(f"Response data: {json.dumps(response_data, indent=2)}")
        return response_data.get('id')
    else:
        print(f"Error: {response.text}")
        return None

def get_article_details(access_token, environment, kb_id, article_id):
    """Get the created article to verify content"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{kb_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    response = requests.get(url, headers=headers)
    print(f"Get article response status: {response.status_code}")
    
    if response.status_code == 200:
        article_data = response.json()
        print(f"Retrieved article data: {json.dumps(article_data, indent=2)}")
        
        if 'faq' in article_data:
            faq = article_data['faq']
            print(f"\nFAQ Question: {faq.get('question', 'N/A')}")
            print(f"FAQ Answer: {faq.get('answer', 'N/A')}")
        else:
            print("No FAQ data found in article")
    else:
        print(f"Error retrieving article: {response.text}")

def main():
    # Your credentials
    client_id = "965b7794-4f51-4cce-93e4-bdbee5b43d6d"
    client_secret = "FoQJ6-1yLpx5XGDc4hNIw7l6v2LKyxoehSqFbaDt-ho"
    environment = "mypurecloud.com"
    kb_id = "45bcca2b-2d16-4e8b-ba3e-982083def51e"
    
    try:
        print("Authenticating...")
        access_token = authenticate(client_id, client_secret, environment)
        print("✅ Authentication successful!")
        
        print("\nCreating test article...")
        article_id = create_test_article(access_token, environment, kb_id)
        
        if article_id:
            print(f"\n✅ Article created with ID: {article_id}")
            print("\nRetrieving article to verify content...")
            get_article_details(access_token, environment, kb_id, article_id)
        else:
            print("❌ Failed to create article")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()