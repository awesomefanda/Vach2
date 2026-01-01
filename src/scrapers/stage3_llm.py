"""
Stage 3: Targeted LLM Extraction
Only processes articles that passed Stage 2 RAG filter
Uses small, fast LLM (Llama-3.2-1B or 3B) on relevant chunks only
"""

import json
import re
from typing import List, Dict, Optional
import ollama
from difflib import SequenceMatcher
from config.settings import TARGET_CITY, OLLAMA_HOST
from config.logging_config import get_logger
from src.database.operations import DatabaseOperations

logger = get_logger(__name__)


class TargetedLLMExtractor:
    """
    Stage 3: Lightweight LLM processing
    Only processes relevant chunks from Stage 2
    Uses tiny, fast model (Llama-3.2-1B recommended)
    """
    
    # Simplified prompt for small model with focused input
    EXTRACTION_PROMPT = """Extract project info from this text about {city}.

Text:
{text}

Return JSON only (no markdown):
{{
  "project_name": "exact name or brief description",
  "location": "neighborhood in {city}",
  "status": "announced|approved|in_progress|completed|delayed|cancelled",
  "description": "one sentence summary"
}}

If no clear project, return: {{"project_name": null}}

JSON:"""
    
    def __init__(self, model: str = "llama3.2:3b"):
        """
        Initialize with small, fast model
        
        Recommended models (from smallest to largest):
        - llama3.2:1b (fastest, 1GB RAM)
        - llama3.2:3b (balanced, 2GB RAM)
        - qwen2.5:3b (good quality, 2GB RAM)
        """
        self.model = model
        self.host = OLLAMA_HOST
        self.db = DatabaseOperations()
        
        # Test connection
        try:
            ollama.list()
            logger.info(f"✓ Connected to Ollama, using model: {model}")
        except Exception as e:
            logger.error(f"✗ Failed to connect to Ollama: {e}")
            raise
    
    def _clean_json_response(self, response: str) -> str:
        """Extract clean JSON from LLM response"""
        # Remove markdown
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        
        # Extract JSON object
        start = response.find('{')
        end = response.rfind('}')
        
        if start >= 0 and end >= 0:
            return response[start:end+1].strip()
        
        return response.strip()
    
    def _find_matching_project(self, project_name: str) -> Optional[any]:
        """
        Find existing project with fuzzy matching
        """
        normalized_new = project_name.lower().replace('project', '').strip()
        
        all_projects = self.db.get_all_projects()
        
        best_match = None
        best_score = 0.0
        
        for existing in all_projects:
            if not existing.project_name:
                continue
            
            normalized_existing = existing.project_name.lower().replace('project', '').strip()
            
            # Calculate similarity
            similarity = SequenceMatcher(None, normalized_new, normalized_existing).ratio()
            
            if similarity > 0.8 and similarity > best_score:
                best_score = similarity
                best_match = existing
        
        if best_match:
            logger.info(f"Found match: '{project_name}' → '{best_match.project_name}' ({best_score:.0%})")
        
        return best_match
    
    def extract_from_chunks(self, article_id: int, article_url: str, 
                           relevant_chunks: List[str]) -> Dict:
        """
        Extract project info from relevant chunks only
        Much faster than processing full article
        """
        try:
            # Combine relevant chunks (should be ~500-1500 chars total)
            combined_text = "\n\n".join(relevant_chunks)
            
            # Truncate if still too long (shouldn't be with chunks)
            if len(combined_text) > 2000:
                combined_text = combined_text[:2000]
            
            logger.debug(f"Processing {len(combined_text)} chars from {len(relevant_chunks)} chunks")
            
            # Format prompt
            prompt = self.EXTRACTION_PROMPT.format(
                city=TARGET_CITY,
                text=combined_text
            )
            
            # Call small LLM (should be very fast on small input)
            response = ollama.generate(
                model=self.model,
                prompt=prompt,
                options={
                    'temperature': 0.1,
                    'num_predict': 200,  # Short response expected
                }
            )
            
            response_text = response['response']
            
            # Parse JSON
            cleaned = self._clean_json_response(response_text)
            data = json.loads(cleaned)
            
            # Check if project found
            if not data.get('project_name'):
                logger.debug("No project found in chunks")
                return None
            
            # Add metadata
            data['source_url'] = article_url
            data['confidence_score'] = 0.8  # High confidence since RAG pre-filtered
            
            logger.info(f"✓ Extracted: {data['project_name']}")
            return data
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.debug(f"Response was: {cleaned[:200]}")
            return None
        except Exception as e:
            logger.error(f"Extraction failed: {e}")
            return None
    
    def process_relevant_article(self, article_data: Dict) -> bool:
        """
        Process a single article from Stage 2
        Returns True if project was extracted/updated
        """
        article_id = article_data['article_id']
        article_url = article_data['article_url']
        relevant_chunks = article_data['relevant_chunks']
        
        try:
            # Extract from relevant chunks only
            project_data = self.extract_from_chunks(
                article_id, article_url, relevant_chunks
            )
            
            if not project_data:
                # Mark as processed even if no project
                self.db.mark_article_processed(article_id)
                return False
            
            # Check for existing project
            existing = self._find_matching_project(project_data['project_name'])
            
            if existing:
                # Update existing project
                self.db.add_project_update(
                    project_id=existing.id,
                    status=project_data.get('status', 'unknown'),
                    source_url=article_url,
                    source_type='news',
                    notes=project_data.get('description')
                )
                logger.info(f"Updated: {existing.project_name}")
            else:
                # Create new project
                project_id = self.db.add_project(project_data)
                
                if project_id:
                    self.db.add_project_update(
                        project_id=project_id,
                        status=project_data.get('status', 'announced'),
                        source_url=article_url,
                        source_type='news',
                        notes=f"Initial: {project_data.get('description')}"
                    )
                    logger.info(f"Created: {project_data['project_name']}")
            
            # Mark as processed
            self.db.mark_article_processed(article_id)
            return True
            
        except Exception as e:
            logger.error(f"Failed to process article {article_id}: {e}")
            self.db.mark_article_processed(article_id, error=str(e))
            return False
    
    def process_batch(self, relevant_articles: List[Dict]) -> Dict[str, int]:
        """
        Process batch of relevant articles from Stage 2
        """
        stats = {
            'processed': 0,
            'projects_found': 0,
            'projects_new': 0,
            'projects_updated': 0
        }
        
        logger.info("=" * 60)
        logger.info("STAGE 3: TARGETED LLM EXTRACTION")
        logger.info("=" * 60)
        logger.info(f"Processing {len(relevant_articles)} relevant articles")
        logger.info(f"Using model: {self.model}")
        logger.info("=" * 60)
        
        for idx, article in enumerate(relevant_articles, 1):
            logger.info(f"\n[{idx}/{len(relevant_articles)}] {article['article_title'][:60]}")
            logger.info(f"Relevance: {article['relevance_score']:.0%}")
            
            success = self.process_relevant_article(article)
            
            stats['processed'] += 1
            if success:
                stats['projects_found'] += 1
        
        logger.info("\n" + "=" * 60)
        logger.info("STAGE 3 COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Processed: {stats['processed']} articles")
        logger.info(f"Projects found: {stats['projects_found']}")
        logger.info("=" * 60)
        
        return stats


def main():
    """Run Stage 3 standalone"""
    print("\n" + "=" * 70)
    print("STAGE 3: TARGETED LLM EXTRACTION")
    print("=" * 70)
    print("\nOnly processing relevant articles from Stage 2")
    print("Using small, fast LLM on focused text chunks")
    print("=" * 70 + "\n")
    
    # Import Stage 2 to get relevant articles
    from src.scrapers.stage2_rag import RAGGatekeeper
    
    # Get relevant articles from Stage 2
    rag = RAGGatekeeper()
    relevant_articles = rag.filter_relevant_articles(top_n=50)
    
    if not relevant_articles:
        print("No relevant articles found. Run Stage 1 and Stage 2 first.")
        return
    
    print(f"Found {len(relevant_articles)} relevant articles from Stage 2")
    print("\nStarting LLM extraction...\n")
    
    # Process with LLM
    extractor = TargetedLLMExtractor(model="llama3.2:3b")
    stats = extractor.process_batch(relevant_articles)
    
    print("\n" + "=" * 70)
    print("✅ Stage 3 Complete")
    print("=" * 70)
    print(f"Articles processed: {stats['processed']}")
    print(f"Projects extracted: {stats['projects_found']}")
    print("\n" + "=" * 70)
    print("View results:")
    print("  streamlit run ui/streamlit_app.py")
    print("=" * 70)


if __name__ == "__main__":
    main()