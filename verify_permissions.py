#!/usr/bin/env python3
"""
Verify that the OAuth client has the required permissions for knowledge base import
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

def check_token_scopes(access_token, environment):
    """Check what scopes the current token has"""
    
    base_url = f"https://api.{environment}"
    token_url = f"{base_url}/api/v2/tokens/me"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(token_url, headers=headers)
        
        if response.status_code == 200:
            token_info = response.json()
            
            logger.info("🔍 Token Information:")
            logger.info(f"Organization: {token_info.get('organization', {}).get('name', 'Unknown')}")
            
            # Check scopes
            scopes = token_info.get('scope', [])
            if isinstance(scopes, str):
                scopes = scopes.split(' ')
            
            logger.info(f"Current scopes: {scopes}")
            
            # Check for required scopes
            required_scopes = [
                'knowledge',
                'contentmanagement'
            ]
            
            optional_scopes = [
                'knowledge:readonly',
                'contentmanagement:readonly',
                'uploads',
                'workspaces'
            ]
            
            logger.info("\n📋 Scope Analysis:")
            
            missing_required = []
            for scope in required_scopes:
                if scope in scopes:
                    logger.info(f"✅ Required: {scope}")
                else:
                    logger.error(f"❌ Missing Required: {scope}")
                    missing_required.append(scope)
            
            for scope in optional_scopes:
                if scope in scopes:
                    logger.info(f"✅ Optional: {scope}")
                else:
                    logger.info(f"⚪ Optional (not present): {scope}")
            
            if missing_required:
                logger.error(f"\n🚨 MISSING REQUIRED SCOPES: {missing_required}")
                logger.error("Please add these scopes to your OAuth client in Genesys Cloud Admin")
                return False
            else:
                logger.info("\n✅ All required scopes are present!")
                return True
                
        else:
            logger.error(f"Cannot get token info: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error checking token scopes: {e}")
        return False

def test_knowledge_base_access(access_token, environment, knowledge_base_id):
    """Test knowledge base access"""
    
    base_url = f"https://api.{environment}"
    kb_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(kb_url, headers=headers)
        
        if response.status_code == 200:
            logger.info("✅ Knowledge base access: OK")
            return True
        else:
            logger.error(f"❌ Knowledge base access failed: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"Knowledge base access error: {e}")
        return False

def test_content_management_access(access_token, environment):
    """Test content management access"""
    
    base_url = f"https://api.{environment}"
    cm_url = f"{base_url}/api/v2/contentmanagement/workspaces"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(cm_url, headers=headers)
        
        if response.status_code == 200:
            logger.info("✅ Content management access: OK")
            workspaces = response.json()
            logger.info(f"Available workspaces: {len(workspaces.get('entities', []))}")
            return True
        elif response.status_code == 403:
            logger.error("❌ Content management access: FORBIDDEN")
            logger.error("This indicates missing 'contentmanagement' scope")
            return False
        else:
            logger.error(f"❌ Content management access failed: {response.status_code}")
            return False
            
    except Exception as e:
        logger.error(f"Content management access error: {e}")
        return False

def test_import_job_access(access_token, environment, knowledge_base_id):
    """Test import job creation access"""
    
    base_url = f"https://api.{environment}"
    import_url = f"{base_url}/api/v2/knowledge/knowledgebases/{knowledge_base_id}/import/jobs"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try to get existing import jobs (read-only test)
    try:
        response = requests.get(import_url, headers=headers)
        
        if response.status_code == 200:
            logger.info("✅ Import job access: OK")
            return True
        elif response.status_code == 403:
            logger.error("❌ Import job access: FORBIDDEN")
            return False
        else:
            logger.info(f"⚪ Import job access: {response.status_code} (might be OK)")
            return True  # Some endpoints return 404 when empty, which is fine
            
    except Exception as e:
        logger.error(f"Import job access error: {e}")
        return False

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
        logger.info("✅ Authentication successful")
        
        logger.info("\n" + "="*60)
        logger.info("GENESYS CLOUD PERMISSION VERIFICATION")
        logger.info("="*60)
        
        # Check token scopes
        logger.info("\n1. Checking OAuth scopes...")
        scopes_ok = check_token_scopes(access_token, config['genesys_cloud']['environment'])
        
        # Test knowledge base access
        logger.info("\n2. Testing knowledge base access...")
        kb_ok = test_knowledge_base_access(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Test content management access
        logger.info("\n3. Testing content management access...")
        cm_ok = test_content_management_access(access_token, config['genesys_cloud']['environment'])
        
        # Test import job access
        logger.info("\n4. Testing import job access...")
        import_ok = test_import_job_access(
            access_token,
            config['genesys_cloud']['environment'],
            config['genesys_cloud']['knowledge_base_id']
        )
        
        # Summary
        logger.info("\n" + "="*60)
        logger.info("PERMISSION VERIFICATION SUMMARY")
        logger.info("="*60)
        
        all_good = scopes_ok and kb_ok and cm_ok and import_ok
        
        if all_good:
            logger.info("🎉 ALL PERMISSIONS VERIFIED!")
            logger.info("You can now run the automated import workflow.")
        else:
            logger.error("❌ PERMISSION ISSUES DETECTED")
            logger.error("Please update your OAuth client scopes in Genesys Cloud Admin.")
            logger.error("See PERMISSION_SETUP_GUIDE.md for detailed instructions.")
        
        return all_good
        
    except Exception as e:
        logger.error(f"Verification error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)