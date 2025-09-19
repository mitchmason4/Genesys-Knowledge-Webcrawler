# Genesys Cloud Knowledge Base Web Crawler

A Python script that crawls business websites and automatically populates a Genesys Cloud knowledge base with chunked, readable content.

## Features

- **Smart Web Crawling**: Crawls websites while respecting robots.txt and rate limits
- **Content Extraction**: Intelligently extracts meaningful content from web pages
- **Content Chunking**: Splits large content into digestible knowledge articles
- **Genesys Cloud Integration**: Automatically uploads articles to your knowledge base
- **Concurrent Processing**: Multi-threaded crawling for efficiency
- **Dry Run Mode**: Test crawling and chunking without uploading

## Prerequisites

1. **Python 3.7+**
2. **Genesys Cloud Organization** with Knowledge Management enabled
3. **OAuth Client** configured in Genesys Cloud with appropriate permissions

## Installation

1. Clone or download the script files
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Genesys Cloud Setup

1. **Create OAuth Client**:
   - Go to Admin > Integrations > OAuth
   - Create new client with grant type "Client Credentials"
   - Note the Client ID and Client Secret

2. **Get Knowledge Base ID**:
   - Go to Admin > Knowledge > Knowledge Bases
   - Select your knowledge base and note the ID from the URL

3. **Required Permissions**:
   - `knowledge:knowledgebase:add`
   - `knowledge:document:add`

## Usage

### Basic Usage
```bash
python genesys_web_crawler.py https://example.com \
  --client-id YOUR_CLIENT_ID \
  --client-secret YOUR_CLIENT_SECRET \
  --environment mypurecloud.com \
  --knowledge-base-id YOUR_KB_ID
```

### Advanced Options
```bash
python genesys_web_crawler.py https://example.com \
  --client-id YOUR_CLIENT_ID \
  --client-secret YOUR_CLIENT_SECRET \
  --environment mypurecloud.com \
  --knowledge-base-id YOUR_KB_ID \
  --max-pages 100 \
  --delay 2.0 \
  --dry-run
```

### Parameters

- `url`: The business homepage URL to start crawling from
- `--client-id`: Your Genesys Cloud OAuth client ID
- `--client-secret`: Your Genesys Cloud OAuth client secret  
- `--environment`: Your Genesys Cloud environment (e.g., mypurecloud.com, mypurecloud.ie)
- `--knowledge-base-id`: The ID of your target knowledge base
- `--max-pages`: Maximum number of pages to crawl (default: 50)
- `--delay`: Delay between requests in seconds (default: 1.0)
- `--dry-run`: Only crawl and chunk content, save to JSON file instead of uploading

## How It Works

1. **Discovery**: Starts from the homepage and discovers internal links
2. **Crawling**: Visits each page and extracts meaningful content
3. **Content Processing**: Cleans HTML and extracts text content
4. **Chunking**: Splits large content into smaller, readable articles
5. **Upload**: Creates knowledge articles in Genesys Cloud

## Content Filtering

The crawler automatically filters out:
- External domains
- Binary files (PDFs, images, etc.)
- Admin/login pages
- Navigation and footer content
- JavaScript and CSS

## Chunking Strategy

- Maximum chunk size: 2000 characters (configurable)
- Overlap between chunks: 200 characters
- Preserves sentence boundaries
- Creates numbered parts for multi-chunk articles

## Troubleshooting

### Authentication Issues
- Verify client ID and secret are correct
- Ensure OAuth client has proper permissions
- Check that the environment URL is correct

### Crawling Issues
- Some sites may block automated crawling
- Increase delay between requests if getting rate limited
- Check robots.txt compliance

### Upload Issues
- Verify knowledge base ID is correct
- Ensure knowledge base is published and active
- Check API rate limits

## Example Output

```
2024-01-15 10:30:15 - INFO - Starting crawl of https://example.com
2024-01-15 10:30:16 - INFO - Crawling: https://example.com
2024-01-15 10:30:17 - INFO - Crawling: https://example.com/about
2024-01-15 10:30:18 - INFO - Crawling: https://example.com/services
...
2024-01-15 10:35:22 - INFO - Crawled 25 pages with content
2024-01-15 10:35:23 - INFO - Chunking content into knowledge articles
2024-01-15 10:35:24 - INFO - Created 45 knowledge articles
2024-01-15 10:35:25 - INFO - Uploading articles to Genesys Cloud
2024-01-15 10:35:26 - INFO - Successfully authenticated with Genesys Cloud
2024-01-15 10:35:27 - INFO - Created article: About Us - Company Overview
...
2024-01-15 10:40:15 - INFO - Successfully uploaded 45/45 articles
```

## Security Notes

- Store credentials securely (environment variables recommended)
- Use least-privilege OAuth permissions
- Monitor API usage and costs
- Review crawled content before publishing

## License

This script is provided as-is for educational and business use.