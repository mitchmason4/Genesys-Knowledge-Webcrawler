#!/usr/bin/env python3
"""
Export crawled articles to the correct Genesys Cloud CSV format
Based on the sample format provided
"""

import json
import csv
import logging
import uuid
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_articles():
    """Load articles from knowledge_articles.json"""
    try:
        with open('knowledge_articles.json', 'r', encoding='utf-8') as f:
            articles = json.load(f)
        
        logger.info(f"✅ Loaded {len(articles)} articles")
        return articles
        
    except FileNotFoundError:
        logger.error("❌ knowledge_articles.json not found")
        logger.error("Please run the crawler first to generate content")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON: {e}")
        return None

def clean_content(content):
    """Clean content for Genesys Cloud"""
    if not content:
        return ""
    
    # Remove excessive whitespace
    content = ' '.join(content.split())
    
    # Remove problematic characters
    content = content.replace('\r', ' ').replace('\n', ' ')
    
    # Limit length to reasonable size
    if len(content) > 4000:
        content = content[:3997] + "..."
    
    return content

def clean_title(title):
    """Clean title for Genesys Cloud compatibility"""
    if not title:
        return "Untitled Article"
    
    # Remove HTML entities
    title = title.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    
    # Remove invalid characters
    invalid_chars = ['~', '`', '^', '*', '=', '|', '<', '>']
    for char in invalid_chars:
        title = title.replace(char, '-')
    
    # Limit title length
    if len(title) > 200:
        title = title[:197] + "..."
    
    return title

def create_genesys_content_block(content):
    """Create Genesys Cloud content block structure"""
    
    # Split content into paragraphs (simple approach)
    paragraphs = content.split('. ')
    
    blocks = []
    
    for paragraph in paragraphs:
        if paragraph.strip():
            # Add period back if it was removed by split
            if not paragraph.endswith('.') and not paragraph.endswith('!') and not paragraph.endswith('?'):
                paragraph += '.'
            
            block = {
                "type": "Paragraph",
                "paragraph": {
                    "blocks": [
                        {
                            "type": "Text",
                            "text": {
                                "text": paragraph.strip()
                            }
                        }
                    ],
                    "properties": {
                        "fontType": "Paragraph"
                    }
                }
            }
            blocks.append(block)
    
    # If no paragraphs were created, create a single block with all content
    if not blocks:
        blocks = [
            {
                "type": "Paragraph",
                "paragraph": {
                    "blocks": [
                        {
                            "type": "Text",
                            "text": {
                                "text": content
                            }
                        }
                    ],
                    "properties": {
                        "fontType": "Paragraph"
                    }
                }
            }
        ]
    
    return {"blocks": blocks}

def export_to_genesys_csv(articles, filename=None):
    """Export articles to correct Genesys Cloud CSV format"""
    
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"genesys_correct_import_{timestamp}.csv"
    
    logger.info(f"📝 Exporting to {filename} using correct Genesys format")
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        # Correct Genesys Cloud CSV format
        fieldnames = ['articleId', 'state', 'title', 'contentId', 'content', 'contentName', 'contentPriority']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
        
        # Write header
        writer.writeheader()
        
        # Write articles
        exported_count = 0
        for article in articles:
            try:
                title = clean_title(article.get('title', ''))
                content = clean_content(article.get('content', ''))
                
                # Skip articles with no meaningful content
                if len(content.strip()) < 50:
                    logger.warning(f"Skipping article with minimal content: {title[:50]}...")
                    continue
                
                # Generate unique IDs
                article_id = str(uuid.uuid4())
                content_id = str(uuid.uuid4())
                
                # Create Genesys content block structure
                content_blocks = create_genesys_content_block(content)
                
                # Convert to JSON string (with escaped quotes)
                content_json = json.dumps(content_blocks, separators=(',', ':'))
                
                writer.writerow({
                    'articleId': article_id,
                    'state': 'Draft',
                    'title': title,
                    'contentId': content_id,
                    'content': content_json,
                    'contentName': 'Default',
                    'contentPriority': 1
                })
                
                exported_count += 1
                
            except Exception as e:
                logger.error(f"Error exporting article: {e}")
    
    logger.info(f"✅ Exported {exported_count} articles to {filename}")
    return filename, exported_count

def create_updated_instructions(csv_filename, article_count):
    """Create updated import instructions"""
    
    instructions = f"""
# Genesys Cloud Knowledge Base Import Instructions
## CORRECT FORMAT VERSION

## File Information
- **CSV File**: {csv_filename}
- **Articles**: {article_count}
- **Format**: Correct Genesys Cloud format with content blocks
- **Generated**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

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
- Upload the file: `{csv_filename}`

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
{{
  "blocks": [
    {{
      "type": "Paragraph",
      "paragraph": {{
        "blocks": [
          {{
            "type": "Text", 
            "text": {{
              "text": "Your content here"
            }}
          }}
        ],
        "properties": {{
          "fontType": "Paragraph"
        }}
      }}
    }}
  ]
}}
```

This ensures content is properly formatted and displayed in Genesys Cloud.
"""
    
    instructions_filename = f"CORRECT_IMPORT_INSTRUCTIONS_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    
    with open(instructions_filename, 'w', encoding='utf-8') as f:
        f.write(instructions)
    
    logger.info(f"📋 Created updated import instructions: {instructions_filename}")
    return instructions_filename

def main():
    """Main export function with correct format"""
    
    logger.info("🚀 EXPORTING ARTICLES IN CORRECT GENESYS FORMAT")
    logger.info("="*60)
    
    # Load articles
    articles = load_articles()
    if not articles:
        return False
    
    # Export to correct CSV format
    csv_filename, exported_count = export_to_genesys_csv(articles)
    
    if exported_count == 0:
        logger.error("❌ No articles were exported")
        return False
    
    # Create updated instructions
    instructions_file = create_updated_instructions(csv_filename, exported_count)
    
    logger.info("\n" + "🎉" * 20)
    logger.info("EXPORT COMPLETED WITH CORRECT FORMAT!")
    logger.info("🎉" * 20)
    logger.info(f"\n📁 Files created:")
    logger.info(f"   • {csv_filename} - CORRECT format CSV file")
    logger.info(f"   • {instructions_file} - Updated instructions")
    logger.info(f"\n📊 Summary:")
    logger.info(f"   • {exported_count} articles in correct format")
    logger.info(f"   • Content structured as JSON blocks")
    logger.info(f"   • Includes all required Genesys fields")
    logger.info(f"\n🔄 Next Steps:")
    logger.info(f"   1. Use {csv_filename} for import (NOT the previous file)")
    logger.info(f"   2. Follow {instructions_file} for import steps")
    logger.info(f"   3. Import should now work correctly with content!")
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)