# Automated Knowledge Base Import Setup

## Overview

This setup enables automated upload of crawled articles to your Genesys Cloud knowledge base using the proper import workflow.

## Step-by-Step Setup

### 1. Update OAuth Client Permissions

**CRITICAL**: Your OAuth client needs additional permissions for automated import.

1. **Log into Genesys Cloud Admin**
   - Go to **Admin** → **Integrations** → **OAuth**

2. **Find your OAuth client** and add these scopes:
   - `knowledge` - Knowledge base access
   - `contentmanagement` - Content management access
   - `uploads` (if available) - File upload capabilities

3. **Save the changes**

### 2. Verify Permissions

Run the permission verification script:

```bash
python3 verify_permissions.py
```

This will check if your OAuth client has the required permissions. If you see errors, go back to step 1.

### 3. Test with Sample Articles

Run a small test to verify everything works:

```bash
python3 test_automated_import.py
```

This creates 2 test articles. Check your Genesys Cloud knowledge base to see if they appear with content.

### 4. Run Full Import

If the test succeeds, import all your crawled articles:

```bash
python3 automated_knowledge_importer.py
```

This will import all articles from `knowledge_articles.json`.

### 5. Use Updated Crawler

The main crawler now uses the automated import:

```bash
python3 genesys_web_crawler.py https://example.com --client-id YOUR_ID --client-secret YOUR_SECRET --environment mypurecloud.com --knowledge-base-id YOUR_KB_ID
```

## Troubleshooting

### Permission Errors
- **Error**: "Cannot access workspaces" or "Forbidden"
- **Solution**: Add `contentmanagement` scope to your OAuth client

### Upload Errors
- **Error**: "Document creation failed"
- **Solution**: Ensure your OAuth client has workspace access permissions

### Import Job Errors
- **Error**: "Upload Key must not be null"
- **Solution**: The file upload step failed. Check content management permissions.

### Timeout Errors
- **Error**: "Import job timed out"
- **Solution**: Large imports may take longer. The articles might still be processing.

## What's Different Now

### Before (Broken)
- Used direct document creation API
- Created empty article shells
- Content was not stored
- Manual publishing failed

### After (Working)
- Uses proper import workflow
- Uploads CSV files to content management
- Creates import jobs
- Content is properly stored and visible

## Files Created

- `verify_permissions.py` - Check OAuth permissions
- `test_automated_import.py` - Test with sample articles
- `automated_knowledge_importer.py` - Main import functionality
- `PERMISSION_SETUP_GUIDE.md` - Detailed permission setup
- Updated `genesys_web_crawler.py` - Uses new import method

## Success Indicators

✅ Permission verification passes
✅ Test articles appear with content in Genesys Cloud
✅ Full import completes without errors
✅ Articles are visible and searchable in knowledge base

## Next Steps

After successful setup:
1. Run regular crawls to update your knowledge base
2. Monitor import job results
3. Customize import settings as needed (append vs replace)
4. Set up automated scheduling if desired