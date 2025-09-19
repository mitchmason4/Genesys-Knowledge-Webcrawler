
# Genesys Cloud Knowledge Base Import Instructions
## CORRECT FORMAT VERSION

## File Information
- **CSV File**: genesys_correct_import_20250918_125443.csv
- **Articles**: 28
- **Format**: Correct Genesys Cloud format with content blocks
- **Generated**: 2025-09-18 12:54:43

## Import Steps

### 1. Log into Genesys Cloud
- Go to your Genesys Cloud organization
- Navigate to **Admin** → **Knowledge** → **Knowledge Bases**

### 2. Select Your Knowledge Base
- Find and select your target knowledge base
- Click on it to open the management interface

### 3. Import Articles
- Look for **Import** or **Upload** button
- Select **Import from CSV**
- Upload the file: `genesys_correct_import_20250918_125443.csv`

### 4. Configure Import Settings
- **File Type**: CSV
- **Import Mode**: Append (recommended) or Replace
- **Field Mapping**: Should auto-detect with correct headers:
  - articleId → Article ID
  - state → State
  - title → Title  
  - contentId → Content ID
  - content → Content (JSON blocks)
  - contentName → Content Name
  - contentPriority → Priority

### 5. Start Import
- Review the preview
- Start the import process
- Monitor import job status

### 6. Verify Results
- Check that articles appear with proper content
- Content should be formatted in blocks/paragraphs
- Publish articles if needed

## Key Differences from Previous Format

✅ **Correct Format Features:**
- Uses articleId and contentId fields
- Content is structured as JSON blocks
- Includes state, contentName, and priority fields
- Compatible with Genesys Cloud's expected format

❌ **Previous Format Issues:**
- Used simple Title/Body/ExternalUrl format
- Content was plain text, not JSON blocks
- Missing required ID fields
- Import would fail or not preserve content

## Content Structure

The content field uses Genesys Cloud's block structure:
```json
{
  "blocks": [
    {
      "type": "Paragraph",
      "paragraph": {
        "blocks": [
          {
            "type": "Text", 
            "text": {
              "text": "Your content here"
            }
          }
        ],
        "properties": {
          "fontType": "Paragraph"
        }
      }
    }
  ]
}
```

This ensures content is properly formatted and displayed in Genesys Cloud.
