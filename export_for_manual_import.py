#!/usr/bin/env python3
"""
Export crawled articles to CSV format for manual import into Genesys Cloud
This is the most reliable method to get content into the knowledge base
"""

import json
import csv
import logging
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
    """Clean content for CSV export"""
    if not content:
        return ""
    
    # Remove excessive whitespace
    content = ' '.join(content.split())
    
    # Remove problematic characters that might break CSV
    content = content.replace('\r', ' ').replace('\n', ' ')
    
    # Limit length to reasonable size for knowledge base
    if len(content) > 5000:
        content = content[:4997] + "..."
    
    return content

def clean_title(title):
    """Clean title for Genesys Cloud compatibility"""
    if not title:
        return "Untitled Article"
    
    # Remove HTML entities
    title = title.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    
    # Remove invalid characters for Genesys Cloud
    invalid_chars = ['~', '`', '^', '*', '=', '|', '<', '>']
    for char in invalid_chars:
        title = title.replace(char, '-')
    
    # Limit title length
    if len(title) > 200:
        title = title[:197] + "..."
    
    return title

def export_to_csv(articles, filename=None):
    """Export articles to CSV format for Genesys Cloud import"""
    
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"genesys_knowledge_import_{timestamp}.csv"
    
    logger.info(f"📝 Exporting to {filename}")
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        # Genesys Cloud CSV format
        fieldnames = ['Title', 'Body', 'ExternalUrl']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
        
        # Write header
        writer.writeheader()
        
        # Write articles
        exported_count = 0
        for article in articles:
            try:
                title = clean_title(article.get('title', ''))
                content = clean_content(article.get('content', ''))
                url = article.get('url', '')
                
                # Skip articles with no meaningful content
                if len(content.strip()) < 50:
                    logger.warning(f"Skipping article with minimal content: {title[:50]}...")
                    continue
                
                writer.writerow({
                    'Title': title,
                    'Body': content,
                    'ExternalUrl': url
                })
                
                exported_count += 1
                
            except Exception as e:
                logger.error(f"Error exporting article: {e}")
    
    logger.info(f"✅ Exported {exported_count} articles to {filename}")
    return filename, exported_count

def create_import_instructions(csv_filename, article_count):
    """Create instructions for manual import"""
    
    instructions = f"""
# Genesys Cloud Knowledge Base Import Instructions

## File Information
- **CSV File**: {csv_filename}
- **Articles**: {article_count}
- **Generated**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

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
- Upload the file: `{csv_filename}`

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
"""
    
    instructions_filename = f"IMPORT_INSTRUCTIONS_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    
    with open(instructions_filename, 'w', encoding='utf-8') as f:
        f.write(instructions)
    
    logger.info(f"📋 Created import instructions: {instructions_filename}")
    return instructions_filename

def main():
    """Main export function"""
    
    logger.info("🚀 EXPORTING ARTICLES FOR MANUAL IMPORT")
    logger.info("="*50)
    
    # Load articles
    articles = load_articles()
    if not articles:
        return False
    
    # Export to CSV
    csv_filename, exported_count = export_to_csv(articles)
    
    if exported_count == 0:
        logger.error("❌ No articles were exported")
        return False
    
    # Create instructions
    instructions_file = create_import_instructions(csv_filename, exported_count)
    
    logger.info("\n" + "🎉" * 20)
    logger.info("EXPORT COMPLETED SUCCESSFULLY!")
    logger.info("🎉" * 20)
    logger.info(f"\n📁 Files created:")
    logger.info(f"   • {csv_filename} - CSV file for import")
    logger.info(f"   • {instructions_file} - Step-by-step instructions")
    logger.info(f"\n📊 Summary:")
    logger.info(f"   • {exported_count} articles ready for import")
    logger.info(f"   • Content cleaned and formatted")
    logger.info(f"   • Compatible with Genesys Cloud CSV import")
    logger.info(f"\n🔄 Next Steps:")
    logger.info(f"   1. Open {instructions_file} for detailed instructions")
    logger.info(f"   2. Log into Genesys Cloud Admin")
    logger.info(f"   3. Import {csv_filename} into your knowledge base")
    logger.info(f"   4. Verify articles appear with content")
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)