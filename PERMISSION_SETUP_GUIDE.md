# Genesys Cloud API Client Permission Setup

## Required Permissions for Knowledge Base Import

To enable automated knowledge base import, your OAuth client needs these additional scopes:

### Step-by-Step Instructions:

1. **Log into Genesys Cloud Admin**
   - Go to your Genesys Cloud organization
   - Navigate to **Admin** → **Integrations** → **OAuth**

2. **Find Your OAuth Client**
   - Look for the OAuth client you're using for the knowledge base crawler
   - Click on it to edit

3. **Add Required Scopes**
   Add these scopes to your OAuth client:
   
   **Essential Scopes:**
   - `knowledge` - Knowledge base read/write access
   - `knowledge:readonly` - Knowledge base read access (if separate)
   - `contentmanagement` - Content management system access
   - `uploads` - File upload capabilities (if available)
   
   **Additional Recommended Scopes:**
   - `contentmanagement:readonly` - Content management read access
   - `workspaces` - Workspace management (if available)

4. **Save Changes**
   - Click **Save** to update the OAuth client
   - The changes should take effect immediately

5. **Verify Permissions**
   - Run the permission check script to verify the new scopes are active

## Current vs Required Scopes

### What You Currently Have:
- Basic authentication access
- Knowledge base document creation (limited)

### What You Need to Add:
- Content management access
- File upload capabilities
- Workspace management
- Full knowledge base import permissions

## Troubleshooting

If you can't find certain scopes:
- Some scopes might be named differently in your Genesys Cloud version
- Contact your Genesys Cloud administrator for assistance
- Ensure your organization has the necessary licenses for these features

## Next Steps

After updating permissions:
1. Run the permission verification script
2. Test the automated import workflow
3. Update the main crawler to use the new import method