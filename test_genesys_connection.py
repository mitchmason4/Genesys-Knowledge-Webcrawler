#!/usr/bin/env python3
"""
Test script to verify Genesys Cloud connection and list available knowledge bases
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

def list_knowledge_bases(access_token, environment):
    """List all available knowledge bases"""
    url = f"https://api.{environment}/api/v2/knowledge/knowledgebases"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try to get all knowledge bases with different parameters
    params = {}
    
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    
    return response.json()

def main():
    # Your credentials from config
    client_id = "965b7794-4f51-4cce-93e4-bdbee5b43d6d"
    client_secret = "FoQJ6-1yLpx5XGDc4hNIw7l6v2LKyxoehSqFbaDt-ho"
    environment = "mypurecloud.com"
    
    try:
        print("Authenticating with Genesys Cloud...")
        access_token = authenticate(client_id, client_secret, environment)
        print("✅ Authentication successful!")
        
        print("\nFetching available knowledge bases...")
        kb_data = list_knowledge_bases(access_token, environment)
        
        print(f"\nFound {len(kb_data.get('entities', []))} knowledge bases:")
        print("-" * 60)
        
        for kb in kb_data.get('entities', []):
            name = kb.get('name', 'N/A')
            kb_id = kb.get('id', 'N/A')
            print(f"Name: {name}")
            print(f"ID: {kb_id}")
            print(f"Description: {kb.get('description', 'N/A')}")
            print(f"Published: {kb.get('published', 'N/A')}")
            
            # Highlight if it matches what we're looking for
            if 'MM_webcrawl' in name or 'webcrawl' in name.lower():
                print("🎯 THIS MIGHT BE YOUR KNOWLEDGE BASE!")
            
            print("-" * 60)
            
        if not kb_data.get('entities'):
            print("No knowledge bases found. You may need to create one first.")
            print("Go to Admin > Knowledge > Knowledge Bases in your Genesys Cloud org.")
        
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