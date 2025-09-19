
# Genesys Cloud Knowledge Base Import Instructions

## File Information
- **CSV File**: genesys_knowledge_import_20250918_113518.csv
- **Articles**: 28
- **Generated**: 2025-09-18 11:35:18

## Import Steps

### 1. Log into Genesys Cloud
- Go to your Genesys Cloud organization
- Navigate to **Admin** → **Knowledge** → **Knowledge Bases**

### 2. Select Your Knowledge Base
- Find and select your target knowledge base
- Click on it to open the management interface

### 3. Import Articles
- Look for an **Import** or **Upload** button/option
- Select **Import from CSV** or similar option
- Upload the file: `genesys_knowledge_import_20250918_113518.csv`

### 4. Configure Import Settings
- **Import Mode**: Choose "Append" (to add to existing) or "Replace" (to replace all)
- **File Type**: CSV
- **Mapping**: Ensure fields are mapped correctly:
  - Title → Title
  - Body → Content/Answer
  - ExternalUrl → External URL

### 5. Start Import
- Review the preview if available
- Start the import process
- Monitor the import job status

### 6. Verify Results
- Check that articles appear in your knowledge base
- Verify that content is visible and complete
- Publish articles if they're created in draft state

## Troubleshooting

### If Import Fails
- Check CSV file format and encoding (UTF-8)
- Ensure no articles have empty titles or content
- Try importing smaller batches if the file is large

### If Content is Missing
- Verify the field mapping during import
- Check that the Body field is mapped to the correct content field
- Ensure articles are published, not just in draft state

## File Contents Preview
The CSV contains articles about:
- HP products and services
- AI PCs and laptops
- Printer solutions
- Technical specifications
- Support information

Each article has been cleaned and formatted for optimal import.
