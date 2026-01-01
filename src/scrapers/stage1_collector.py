"""
Stage 1: Lightweight Collector
Fast scraping with HTML noise removal
Stores clean text in SQLite with processed=False flag
"""

import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
import re
from config.settings import RSS_FEEDS, REQUEST_TIMEOUT, RAW_DATA_DIR
from config.logging_config import get_logger
from src.database.operations import DatabaseOperations

logger = get_logger(__name__)


class LightweightCollector:
    """
    Stage 1: Fast collection with HTML cleaning
    No AI processing - just grab and clean text
    """
    
    def __init__(self):
        self.db = DatabaseOperations()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.collected = 0
    
    def _strip_html_noise(self, html: str, url: str) -> str:
        """
        Remove HTML noise: ads, navigation, footers, scripts
        Keep only the main content
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove noise elements
            noise_tags = ['script', 'style', 'nav', 'header', 'footer', 
                         'aside', 'iframe', 'noscript']
            for tag in noise_tags:
                for element in soup.find_all(tag):
                    element.decompose()
            
            # Remove common noise classes
            noise_classes = ['advertisement', 'ad', 'sidebar', 'menu', 
                           'navigation', 'related', 'comments', 'footer',
                           'social', 'share', 'cookie', 'popup']
            for noise_class in noise_classes:
                for element in soup.find_all(class_=re.compile(noise_class, re.I)):
                    element.decompose()
            
            # Try to find main content area
            main_content = (
                soup.find('article') or
                soup.find('main') or
                soup.find('div', class_=re.compile('content|article|main', re.I)) or
                soup.find('body')
            )
            
            if not main_content:
                return ""
            
            # Extract clean text
            text = main_content.get_text(separator='\n', strip=True)
            
            # Clean up whitespace
            text = re.sub(r'\n\s*\n+', '\n\n', text)  # Multiple newlines to double
            text = re.sub(r' +', ' ', text)  # Multiple spaces to single
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"HTML cleaning failed for {url}: {e}")
            return ""
    
    def _fetch_and_clean(self, url: str) -> Optional[str]:
        """
        Fetch URL and return clean text (no HTML noise)
        """
        try:
            response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            
            # Clean HTML
            clean_text = self._strip_html_noise(response.text, url)
            
            return clean_text if len(clean_text) > 200 else None
            
        except Exception as e:
            logger.debug(f"Failed to fetch {url}: {e}")
            return None
    
    def collect_from_rss(self, feed_url: str, source_name: str, limit: int = 50) -> int:
        """
        Collect articles from RSS feed
        Returns number of articles collected
        """
        collected = 0
        
        try:
            logger.info(f"Collecting from: {source_name}")
            
            # Parse RSS
            feed = feedparser.parse(feed_url)
            entries = feed.entries[:limit]
            
            logger.info(f"Found {len(entries)} entries")
            
            for entry in entries:
                try:
                    url = entry.get('link')
                    title = entry.get('title', 'No title')
                    
                    if not url:
                        continue
                    
                    # Check if already in database
                    if self.db.add_article(url, title, "", source_name) is None:
                        logger.debug(f"Already exists: {title[:50]}")
                        continue
                    
                    # Fetch and clean
                    logger.info(f"Fetching: {title[:60]}...")
                    clean_text = self._fetch_and_clean(url)
                    
                    if not clean_text:
                        logger.debug("No clean text extracted")
                        continue
                    
                    # Quick relevance check (basic keyword filter)
                    text_lower = f"{title} {clean_text}".lower()
                    relevant_keywords = [
                        'san jose', 'project', 'construction', 'housing',
                        'development', 'building', 'infrastructure'
                    ]
                    
                    if not any(kw in text_lower for kw in relevant_keywords):
                        logger.debug("Not relevant to San Jose projects")
                        continue
                    
                    # Save clean text with processed=False flag
                    article_id = self.db.add_article(
                        url=url,
                        title=title,
                        content=clean_text,
                        source=source_name,
                        published_date=entry.get('published_parsed')
                    )
                    
                    if article_id:
                        collected += 1
                        logger.info(f"✓ Collected: {title[:60]}")
                
                except Exception as e:
                    logger.error(f"Error processing entry: {e}")
                    continue
            
            logger.info(f"Collected {collected} articles from {source_name}")
            
        except Exception as e:
            logger.error(f"Failed to collect from {feed_url}: {e}")
        
        return collected
    
    def collect_all(self) -> int:
        """
        Run collection from all configured RSS feeds
        """
        total = 0
        
        logger.info("=" * 60)
        logger.info("STAGE 1: LIGHTWEIGHT COLLECTION")
        logger.info("=" * 60)
        
        for feed_url in RSS_FEEDS:
            # Extract source name
            source_name = feed_url.split('/')[2].replace('www.', '')
            
            collected = self.collect_from_rss(feed_url, source_name, limit=50)
            total += collected
        
        self.collected = total
        
        logger.info("=" * 60)
        logger.info(f"STAGE 1 COMPLETE: {total} articles collected")
        logger.info("All articles marked as processed=False")
        logger.info("Ready for Stage 2 (RAG filtering)")
        logger.info("=" * 60)
        
        return total


def main():
    """Run Stage 1 standalone"""
    print("\n" + "=" * 70)
    print("STAGE 1: LIGHTWEIGHT COLLECTION")
    print("=" * 70)
    print("\nFast scraping with HTML noise removal")
    print("No AI processing at this stage")
    print("=" * 70 + "\n")
    
    collector = LightweightCollector()
    count = collector.collect_all()
    
    print("\n" + "=" * 70)
    print(f"✅ Stage 1 Complete: {count} articles collected")
    print("=" * 70)
    print("\nNext step: Run Stage 2 (RAG filtering)")
    print("  python scripts/run_stage2_rag.py")
    print("=" * 70)


if __name__ == "__main__":
    main()