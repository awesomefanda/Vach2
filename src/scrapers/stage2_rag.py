"""
Stage 2: RAG Gatekeeper
Uses embeddings to filter relevant articles BEFORE expensive LLM processing
Only articles with relevant project information pass through
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Tuple
import hashlib
from config.settings import DATA_DIR, TARGET_CITY
from config.logging_config import get_logger
from src.database.operations import DatabaseOperations

logger = get_logger(__name__)


class RAGGatekeeper:
    """
    Stage 2: Semantic filtering using embeddings
    Creates a searchable "brain" of articles
    Only passes relevant articles to Stage 3 (LLM)
    """
    
    # Project-related search queries
    PROJECT_QUERIES = [
        "new construction project announced",
        "housing development approved",
        "infrastructure project planned",
        "building construction started",
        "commercial development completed",
        "office campus expansion",
        "affordable housing project",
        "transit infrastructure project",
        "park renovation project",
        "technology campus development",
        "city council approved project",
        "groundbreaking ceremony",
        "project completion opening"
    ]
    
    def __init__(self):
        self.db = DatabaseOperations()
        
        # Initialize ChromaDB (local vector database)
        chroma_path = DATA_DIR / "chromadb"
        chroma_path.mkdir(parents=True, exist_ok=True)
        
        self.client = chromadb.PersistentClient(
            path=str(chroma_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Create or get collection
        # Uses default embedding function (all-MiniLM-L6-v2)
        # This is a tiny, fast model that runs locally
        try:
            self.collection = self.client.get_collection("articles")
            logger.info("Loaded existing ChromaDB collection")
        except:
            self.collection = self.client.create_collection(
                name="articles",
                metadata={"description": "San Jose project articles"}
            )
            logger.info("Created new ChromaDB collection")
    
    def _chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        """
        Break text into small chunks for better embedding
        500 chars = ~100 words = sweet spot for semantic search
        """
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # If paragraph is too long, split by sentences
            if len(para) > chunk_size:
                sentences = para.split('. ')
                for sent in sentences:
                    if len(current_chunk) + len(sent) > chunk_size:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = sent
                    else:
                        current_chunk += ". " + sent if current_chunk else sent
            else:
                if len(current_chunk) + len(para) > chunk_size:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = para
                else:
                    current_chunk += "\n\n" + para if current_chunk else para
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def index_articles(self, batch_size: int = 50) -> int:
        """
        Index unprocessed articles into vector database
        Returns number of articles indexed
        """
        logger.info("=" * 60)
        logger.info("STAGE 2: RAG INDEXING")
        logger.info("=" * 60)
        
        # Get unprocessed articles
        articles = self.db.get_unprocessed_articles(limit=batch_size)
        
        if not articles:
            logger.info("No unprocessed articles to index")
            return 0
        
        logger.info(f"Indexing {len(articles)} articles...")
        
        indexed = 0
        
        for article in articles:
            try:
                # Skip if no text
                if not hasattr(article, 'text') or not article.text:
                    logger.debug(f"Article {article.id} has no text")
                    continue
                
                # Create unique ID
                article_hash = hashlib.md5(article.url.encode()).hexdigest()
                
                # Chunk the text
                chunks = self._chunk_text(article.text)
                
                if not chunks:
                    logger.debug(f"No chunks for article {article.id}")
                    continue
                
                logger.info(f"Indexing: {article.title[:60]} ({len(chunks)} chunks)")
                
                # Add chunks to ChromaDB
                # ChromaDB automatically creates embeddings using the default model
                chunk_ids = [f"{article_hash}_{i}" for i in range(len(chunks))]
                
                self.collection.add(
                    documents=chunks,
                    ids=chunk_ids,
                    metadatas=[{
                        "article_id": article.id,
                        "article_url": article.url,
                        "article_title": article.title,
                        "chunk_index": i
                    } for i in range(len(chunks))]
                )
                
                indexed += 1
                logger.info(f"✓ Indexed: {article.title[:60]}")
                
            except Exception as e:
                logger.error(f"Failed to index article {article.id}: {e}")
                continue
        
        logger.info("=" * 60)
        logger.info(f"STAGE 2 INDEXING COMPLETE: {indexed} articles indexed")
        logger.info("=" * 60)
        
        return indexed
    
    def filter_relevant_articles(self, top_n: int = 50) -> List[Dict]:
        """
        Use semantic search to find articles relevant to projects
        Returns list of (article_id, relevant_chunks, relevance_score)
        """
        logger.info("=" * 60)
        logger.info("STAGE 2: RAG FILTERING")
        logger.info("=" * 60)
        
        # Search for each query
        article_scores = {}  # article_id -> (max_score, best_chunks)
        
        for query in self.PROJECT_QUERIES:
            logger.info(f"Searching: '{query}'")
            
            try:
                # Query ChromaDB
                # It automatically compares query embedding to stored embeddings
                results = self.collection.query(
                    query_texts=[query],
                    n_results=10,  # Top 10 chunks per query
                    include=['documents', 'metadatas', 'distances']
                )
                
                # Process results
                if results['ids']:
                    for idx, chunk_id in enumerate(results['ids'][0]):
                        metadata = results['metadatas'][0][idx]
                        document = results['documents'][0][idx]
                        distance = results['distances'][0][idx]
                        
                        # Lower distance = more similar
                        # Convert to similarity score (0-1)
                        similarity = 1 / (1 + distance)
                        
                        article_id = metadata['article_id']
                        
                        # Track best score and chunks for each article
                        if article_id not in article_scores:
                            article_scores[article_id] = {
                                'max_score': similarity,
                                'relevant_chunks': [document],
                                'article_url': metadata['article_url'],
                                'article_title': metadata['article_title']
                            }
                        else:
                            # Update if better score
                            if similarity > article_scores[article_id]['max_score']:
                                article_scores[article_id]['max_score'] = similarity
                            
                            # Add chunk if not duplicate
                            if document not in article_scores[article_id]['relevant_chunks']:
                                article_scores[article_id]['relevant_chunks'].append(document)
            
            except Exception as e:
                logger.error(f"Query failed for '{query}': {e}")
                continue
        
        # Sort by relevance score
        sorted_articles = sorted(
            article_scores.items(),
            key=lambda x: x[1]['max_score'],
            reverse=True
        )[:top_n]
        
        # Format results
        results = []
        for article_id, data in sorted_articles:
            results.append({
                'article_id': article_id,
                'article_title': data['article_title'],
                'article_url': data['article_url'],
                'relevance_score': data['max_score'],
                'relevant_chunks': data['relevant_chunks'][:3]  # Top 3 chunks only
            })
        
        logger.info("=" * 60)
        logger.info(f"STAGE 2 FILTERING COMPLETE: {len(results)} relevant articles found")
        logger.info(f"Filtered out {len(article_scores) - len(results)} low-relevance articles")
        logger.info("=" * 60)
        
        return results
    
    def run_full_pipeline(self, batch_size: int = 50) -> List[Dict]:
        """
        Run complete Stage 2: Index + Filter
        Returns list of relevant articles ready for Stage 3
        """
        # Step 1: Index new articles
        indexed = self.index_articles(batch_size)
        
        # Step 2: Filter for relevance
        relevant = self.filter_relevant_articles(top_n=50)
        
        return relevant


def main():
    """Run Stage 2 standalone"""
    print("\n" + "=" * 70)
    print("STAGE 2: RAG GATEKEEPER")
    print("=" * 70)
    print("\nUsing embeddings to filter relevant articles")
    print("Only ~5% of articles will pass to Stage 3 (LLM)")
    print("=" * 70 + "\n")
    
    rag = RAGGatekeeper()
    
    # Run pipeline
    relevant_articles = rag.run_full_pipeline(batch_size=100)
    
    print("\n" + "=" * 70)
    print(f"✅ Stage 2 Complete: {len(relevant_articles)} relevant articles")
    print("=" * 70)
    
    if relevant_articles:
        print("\nTop 5 most relevant:")
        for i, article in enumerate(relevant_articles[:5], 1):
            print(f"\n{i}. {article['article_title'][:70]}")
            print(f"   Relevance: {article['relevance_score']:.2%}")
            print(f"   Chunks: {len(article['relevant_chunks'])}")
    
    print("\n" + "=" * 70)
    print("Next step: Run Stage 3 (LLM extraction)")
    print("  python scripts/run_stage3_llm.py")
    print("=" * 70)


if __name__ == "__main__":
    main()