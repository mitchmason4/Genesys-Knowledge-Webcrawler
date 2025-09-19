#!/usr/bin/env python3
"""
Genesys Cloud Knowledge Base Web Crawler
Crawls a business website and populates Genesys Cloud knowledge base with chunked content.
"""

import requests
import time
import logging
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import List, Dict, Set
import re
import json
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class KnowledgeArticle:
    """Represents a knowledge article to be created in Genesys Cloud"""
    title: str
    content: str
    url: str
    category: str = "Web Content"
    
class WebCrawler:
    """Web crawler for extracting content from business websites"""
    
    def __init__(self, base_url: str, max_pages: int = 50, delay: float = 1.0):
        self.base_url = base_url
        self.domain = urlparse(base_url).netloc
        self.max_pages = max_pages
        self.delay = delay
        self.visited_urls: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (compatible; GenesysKnowledgeCrawler/1.0)'
        })
    
    def is_valid_url(self, url: str) -> bool:
        """Check if URL should be crawled"""
        parsed = urlparse(url)
        
        # Only crawl same domain
        if parsed.netloc != self.domain:
            return False
            
        # Skip common non-content files
        skip_extensions = {'.pdf', '.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.xml', '.zip'}
        if any(url.lower().endswith(ext) for ext in skip_extensions):
            return False
            
        # Skip common non-content paths
        skip_paths = {'/admin', '/login', '/cart', '/checkout', '/account'}
        if any(path in url.lower() for path in skip_paths):
            return False
            
        return True
    
    def extract_content(self, html: str, url: str) -> Dict[str, str]:
        """Extract meaningful content from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Extract title
        title = soup.find('title')
        title_text = title.get_text().strip() if title else urlparse(url).path
        
        # Extract main content
        content_selectors = [
            'main', 'article', '.content', '#content', 
            '.main-content', '#main-content', '.post-content'
        ]
        
        content = None
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                break
        
        if not content:
            content = soup.find('body')
        
        if content:
            # Clean up text
            text = content.get_text(separator=' ', strip=True)
            text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
            text = text.strip()
        else:
            text = ""
        
        return {
            'title': title_text,
            'content': text,
            'url': url
        }
    
    def crawl_page(self, url: str) -> Dict[str, str]:
        """Crawl a single page and extract content"""
        try:
            logger.info(f"Crawling: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            if 'text/html' not in response.headers.get('content-type', ''):
                return None
                
            return self.extract_content(response.text, url)
            
        except Exception as e:
            logger.error(f"Error crawling {url}: {e}")
            return None
    
    def find_links(self, html: str, base_url: str) -> Set[str]:
        """Extract all valid links from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        links = set()
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            
            if self.is_valid_url(full_url) and full_url not in self.visited_urls:
                links.add(full_url)
        
        return links
    
    def crawl_website(self) -> List[Dict[str, str]]:
        """Crawl entire website starting from base URL"""
        to_visit = {self.base_url}
        articles = []
        
        while to_visit and len(self.visited_urls) < self.max_pages:
            current_batch = list(to_visit)[:10]  # Process in batches
            to_visit -= set(current_batch)
            
            with ThreadPoolExecutor(max_workers=3) as executor:
                future_to_url = {
                    executor.submit(self.crawl_page, url): url 
                    for url in current_batch
                }
                
                for future in as_completed(future_to_url):
                    url = future_to_url[future]
                    self.visited_urls.add(url)
                    
                    try:
                        content = future.result()
                        if content and len(content['content']) > 100:  # Minimum content length
                            articles.append(content)
                            
                            # Find new links to crawl
                            response = self.session.get(url, timeout=10)
                            new_links = self.find_links(response.text, url)
                            to_visit.update(new_links)
                            
                    except Exception as e:
                        logger.error(f"Error processing {url}: {e}")
            
            time.sleep(self.delay)  # Rate limiting
        
        logger.info(f"Crawled {len(articles)} pages with content")
        return articles

class ContentChunker:
    """Chunks content into knowledge base articles"""
    
    def __init__(self, max_chunk_size: int = 2000, overlap: int = 200):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
    
    def chunk_content(self, content: str, title: str, url: str) -> List[KnowledgeArticle]:
        """Split content into manageable chunks"""
        if len(content) <= self.max_chunk_size:
            return [KnowledgeArticle(title=title, content=content, url=url)]
        
        chunks = []
        sentences = re.split(r'[.!?]+', content)
        current_chunk = ""
        chunk_num = 1
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len(current_chunk) + len(sentence) > self.max_chunk_size:
                if current_chunk:
                    chunk_title = f"{title} (Part {chunk_num})"
                    chunks.append(KnowledgeArticle(
                        title=chunk_title,
                        content=current_chunk.strip(),
                        url=url
                    ))
                    chunk_num += 1
                    
                    # Keep overlap from previous chunk
                    overlap_text = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else current_chunk
                    current_chunk = overlap_text + " " + sentence
                else:
                    current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add final chunk
        if current_chunk.strip():
            chunk_title = f"{title} (Part {chunk_num})" if chunk_num > 1 else title
            chunks.append(KnowledgeArticle(
                title=chunk_title,
                content=current_chunk.strip(),
                url=url
            ))
        
        return chunks

class GenesysCloudAPI:
    """Interface for Genesys Cloud Knowledge Base API"""
    
    def __init__(self, client_id: str, client_secret: str, environment: str, knowledge_base_id: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.environment = environment
        self.knowledge_base_id = knowledge_base_id
        self.access_token = None
        self.base_url = f"https://api.{environment}"
    
    def authenticate(self):
        """Authenticate with Genesys Cloud"""
        auth_url = f"https://login.{self.environment}/oauth/token"
        
        data = {
            'grant_type': 'client_credentials',
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        
        response = requests.post(auth_url, data=data)
        response.raise_for_status()
        
        self.access_token = response.json()['access_token']
        logger.info("Successfully authenticated with Genesys Cloud")
    
    def create_knowledge_article(self, article: KnowledgeArticle) -> bool:
        """Create a knowledge article in Genesys Cloud"""
        if not self.access_token:
            self.authenticate()
        
        url = f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/documents"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Clean title to remove invalid characters
        clean_title = article.title
        invalid_chars = ['~', '`', '^', '*', '=', '|', '<', '>']
        for char in invalid_chars:
            clean_title = clean_title.replace(char, '-')
        
        # Prepare article data for Genesys Cloud
        article_data = {
            'type': 'Faq',
            'title': clean_title,
            'faq': {
                'question': clean_title,
                'answer': article.content
            },
            'externalUrl': article.url
        }
        
        try:
            response = requests.post(url, headers=headers, json=article_data)
            response.raise_for_status()
            
            # Log the response details
            response_data = response.json()
            article_id = response_data.get('id', 'Unknown')
            article_state = response_data.get('state', 'Unknown')
            
            logger.info(f"Created article: {clean_title} (ID: {article_id}, State: {article_state})")
            
            # Automatically publish the article to make it accessible
            if article_state == 'Draft':
                logger.info(f"Publishing article to make content accessible...")
                if self.publish_article(article_id):
                    logger.info(f"Article published successfully")
                else:
                    logger.warning(f"Failed to publish article - content may not be accessible")
            
            return True
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                # Token expired, re-authenticate
                self.authenticate()
                headers['Authorization'] = f'Bearer {self.access_token}'
                response = requests.post(url, headers=headers, json=article_data)
                response.raise_for_status()
                logger.info(f"Created article: {clean_title}")
                return True
            else:
                error_details = ""
                try:
                    error_details = e.response.json()
                except:
                    error_details = e.response.text
                logger.error(f"Failed to create article {clean_title}: {e} - Details: {error_details}")
                return False
        except Exception as e:
            logger.error(f"Error creating article {clean_title}: {e}")
            return False
    
    def publish_article(self, article_id: str) -> bool:
        """Publish a draft article to make it accessible"""
        if not self.access_token:
            self.authenticate()
        
        url = f"{self.base_url}/api/v2/knowledge/knowledgebases/{self.knowledge_base_id}/documents/{article_id}"
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        # Update the article to published state
        update_data = {
            'state': 'Published'
        }
        
        try:
            response = requests.patch(url, headers=headers, json=update_data)
            
            if response.status_code == 200:
                response_data = response.json()
                new_state = response_data.get('state', 'Unknown')
                logger.info(f"Article state updated to: {new_state}")
                return new_state == 'Published'
            else:
                logger.error(f"Failed to publish article. Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                # Token expired, re-authenticate
                self.authenticate()
                headers['Authorization'] = f'Bearer {self.access_token}'
                response = requests.patch(url, headers=headers, json=update_data)
                response.raise_for_status()
                response_data = response.json()
                new_state = response_data.get('state', 'Unknown')
                return new_state == 'Published'
            else:
                logger.error(f"HTTP error publishing article: {e}")
                return False
        except Exception as e:
            logger.error(f"Error publishing article: {e}")
            return False

def main():
    """Main function to orchestrate the crawling and knowledge base population"""
    parser = argparse.ArgumentParser(description='Crawl website and populate Genesys Cloud knowledge base')
    parser.add_argument('url', help='Business homepage URL to crawl')
    parser.add_argument('--max-pages', type=int, default=50, help='Maximum pages to crawl')
    parser.add_argument('--client-id', required=True, help='Genesys Cloud client ID')
    parser.add_argument('--client-secret', required=True, help='Genesys Cloud client secret')
    parser.add_argument('--environment', required=True, help='Genesys Cloud environment (e.g., mypurecloud.com)')
    parser.add_argument('--knowledge-base-id', required=True, help='Genesys Cloud knowledge base ID')
    parser.add_argument('--delay', type=float, default=1.0, help='Delay between requests (seconds)')
    parser.add_argument('--dry-run', action='store_true', help='Only crawl and chunk, do not upload to Genesys')
    
    args = parser.parse_args()
    
    try:
        # Initialize crawler
        logger.info(f"Starting crawl of {args.url}")
        crawler = WebCrawler(args.url, max_pages=args.max_pages, delay=args.delay)
        
        # Crawl website
        raw_articles = crawler.crawl_website()
        
        if not raw_articles:
            logger.error("No content found to process")
            return
        
        # Chunk content
        logger.info("Chunking content into knowledge articles")
        chunker = ContentChunker()
        all_articles = []
        
        for raw_article in raw_articles:
            chunks = chunker.chunk_content(
                raw_article['content'],
                raw_article['title'],
                raw_article['url']
            )
            all_articles.extend(chunks)
        
        logger.info(f"Created {len(all_articles)} knowledge articles")
        
        if args.dry_run:
            # Just save to JSON file for review
            output_file = 'knowledge_articles.json'
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump([
                    {
                        'title': article.title,
                        'content': article.content,
                        'url': article.url,
                        'category': article.category
                    }
                    for article in all_articles
                ], f, indent=2, ensure_ascii=False)
            
            logger.info(f"Dry run complete. Articles saved to {output_file}")
            return
        
        # Export articles for manual import (most reliable method)
        logger.info("Exporting articles for manual import to Genesys Cloud")
        
        # Convert articles to dictionary format for export
        article_dicts = [
            {
                'title': article.title,
                'content': article.content,
                'url': article.url
            }
            for article in all_articles
        ]
        
        # Save articles for export
        with open('knowledge_articles.json', 'w', encoding='utf-8') as f:
            json.dump(article_dicts, f, indent=2, ensure_ascii=False)
        
        # Create CSV export for manual import using correct Genesys format
        from export_correct_format import export_to_genesys_csv, create_updated_instructions
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"genesys_correct_import_{timestamp}.csv"
        
        csv_file, exported_count = export_to_genesys_csv(article_dicts, csv_filename)
        instructions_file = create_updated_instructions(csv_file, exported_count)
        
        logger.info(f"✅ Successfully exported {exported_count} articles")
        logger.info(f"📁 Files created:")
        logger.info(f"   • {csv_file} - CSV file for import")
        logger.info(f"   • {instructions_file} - Import instructions")
        logger.info(f"📋 Next steps:")
        logger.info(f"   1. Open {instructions_file} for detailed instructions")
        logger.info(f"   2. Import {csv_file} manually in Genesys Cloud Admin")
        logger.info(f"   3. This ensures articles will contain actual content")
        
    except Exception as e:
        logger.error(f"Script failed: {e}")
        raise

if __name__ == "__main__":
    main()