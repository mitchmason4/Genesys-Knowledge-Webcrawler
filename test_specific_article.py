#!/usr/bin/env python3
"""
Test script to check a specific article by ID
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

def get_article_by_id(access_token, environment, kb_id, article_id):
    """Get a specific article by ID"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases/{kb_id}/documents/{article_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    response = requests.get(url, headers=headers)
    return response

def main():
    # Your credentials
    client_id = "965b7794-4f51-4cce-93e4-bdbee5b43d6d"
    client_secret = "FoQJ6-1yLpx5XGDc4hNIw7l6v2LKyxoehSqFbaDt-ho"
    environment = "mypurecloud.com"
    kb_id = "45bcca2b-2d16-4e8b-ba3e-982083def51e"
    article_id = "9125718a-2738-4cc8-84f0-26188ff069c9"  # The article we just created
    
    try:
        print("Authenticating with Genesys Cloud...")
        access_token = authenticate(client_id, client_secret, environment)
        print("✅ Authentication successful!")
        
        print(f"\nTrying to fetch article: {article_id}")
        response = get_article_by_id(access_token, environment, kb_id, article_id)
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            article = response.json()
            print("✅ Article found!")
            print(f"Title: {article.get('title', 'N/A')}")
            print(f"State: {article.get('state', 'N/A')}")
            print(f"Type: {article.get('type', 'N/A')}")
            
            if 'faq' in article:
                faq = article['faq']
                print(f"Question: {faq.get('question', 'N/A')}")
                answer = faq.get('answer', 'N/A')
                print(f"Answer length: {len(answer)} characters")
                print(f"Answer preview: {answer[:200]}...")
            
        elif response.status_code == 404:
            print("❌ Article not found (404)")
        else:
            print(f"❌ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(f"Error details: {json.dumps(error_data, indent=2)}")
            except:
                print(f"Response text: {response.text}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()