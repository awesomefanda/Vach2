"""
Three-Stage Pipeline Orchestrator
Runs all three stages efficiently on 16GB laptop
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime
import time
from src.scrapers.stage1_collector import LightweightCollector
from src.scrapers.stage2_rag import RAGGatekeeper
from src.scrapers.stage3_llm import TargetedLLMExtractor
from src.database.operations import DatabaseOperations
from config.logging_config import get_logger

logger = get_logger(__name__)


def print_stage_header(stage_num: int, stage_name: str):
    """Print stage header"""
    print("\n" + "=" * 70)
    print(f"STAGE {stage_num}: {stage_name}")
    print("=" * 70)


def print_stats():
    """Print current database statistics"""
    db = DatabaseOperations()
    stats = db.get_statistics()
    
    print("\n" + "─" * 70)
    print("DATABASE STATISTICS")
    print("─" * 70)
    print(f"Total Articles:        {stats['total_articles']}")
    print(f"  └─ Unprocessed:      {stats['unprocessed_articles']}")
    print(f"Total Projects:        {stats['total_projects']}")
    
    if stats['projects_by_status']:
        print("\nProjects by Status:")
        for status, count in stats['projects_by_status'].items():
            if count > 0:
                print(f"  └─ {status.title()}: {count}")
    print("─" * 70)


def run_three_stage_pipeline():
    """
    Run complete three-stage pipeline
    Optimized for 16GB laptop
    """
    start_time = time.time()
    
    print("\n" + "=" * 70)
    print("VACH THREE-STAGE PIPELINE")
    print("=" * 70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    # Show initial stats
    print("\n📊 BEFORE PIPELINE:")
    print_stats()
    
    # ========================================================================
    # STAGE 1: LIGHTWEIGHT COLLECTION
    # ========================================================================
    print_stage_header(1, "LIGHTWEIGHT COLLECTION")
    print("Fast scraping with HTML noise removal")
    print("No AI processing at this stage\n")
    
    stage1_start = time.time()
    
    try:
        collector = LightweightCollector()
        articles_collected = collector.collect_all()
        
        stage1_time = time.time() - stage1_start
        
        print(f"\n✅ Stage 1 Complete in {stage1_time:.1f}s")
        print(f"   Articles collected: {articles_collected}")
        
        if articles_collected == 0:
            print("\n⚠️  No new articles collected")
            print("   All sources may have been scraped recently")
            print("   Or no new relevant articles published")
            return
    
    except Exception as e:
        print(f"\n❌ Stage 1 Failed: {e}")
        logger.error(f"Stage 1 failed: {e}", exc_info=True)
        return
    
    # ========================================================================
    # STAGE 2: RAG GATEKEEPER
    # ========================================================================
    print_stage_header(2, "RAG GATEKEEPER")
    print("Using embeddings to filter relevant articles")
    print("Only ~5-10% will pass to Stage 3\n")
    
    stage2_start = time.time()
    
    try:
        rag = RAGGatekeeper()
        
        # Index new articles
        print("Indexing articles into vector database...")
        indexed = rag.index_articles(batch_size=100)
        
        print(f"✓ Indexed {indexed} articles")
        
        # Filter for relevance
        print("\nFiltering for project-relevant articles...")
        relevant_articles = rag.filter_relevant_articles(top_n=50)
        
        stage2_time = time.time() - stage2_start
        
        print(f"\n✅ Stage 2 Complete in {stage2_time:.1f}s")
        print(f"   Relevant articles found: {len(relevant_articles)}")
        print(f"   Filter efficiency: {len(relevant_articles)/max(indexed,1)*100:.1f}%")
        
        if not relevant_articles:
            print("\n⚠️  No relevant articles found")
            print("   This is normal if articles don't mention projects")
            print("   Try running again later when new articles published")
            return
        
        # Show top articles
        print("\n📰 Top 3 Most Relevant:")
        for i, article in enumerate(relevant_articles[:3], 1):
            print(f"\n{i}. {article['article_title'][:65]}")
            print(f"   Relevance: {article['relevance_score']:.0%}")
    
    except Exception as e:
        print(f"\n❌ Stage 2 Failed: {e}")
        logger.error(f"Stage 2 failed: {e}", exc_info=True)
        return
    
    # ========================================================================
    # STAGE 3: TARGETED LLM EXTRACTION
    # ========================================================================
    print_stage_header(3, "TARGETED LLM EXTRACTION")
    print("Processing only relevant articles with small LLM")
    print("Using chunks identified by Stage 2\n")
    
    stage3_start = time.time()
    
    try:
        # Check if small model is available
        print("Checking for lightweight LLM model...")
        
        import ollama
        models = ollama.list()
        model_names = [m['name'] for m in models.get('models', [])]
        
        # Prefer smallest models
        if any('llama3.2:1b' in m for m in model_names):
            model = 'llama3.2:1b'
            print("✓ Using llama3.2:1b (fastest)")
        elif any('llama3.2:3b' in m for m in model_names):
            model = 'llama3.2:3b'
            print("✓ Using llama3.2:3b (balanced)")
        elif any('qwen' in m for m in model_names):
            model = next(m for m in model_names if 'qwen' in m)
            print(f"✓ Using {model}")
        else:
            print("⚠️  No small model found. Using default (slower)")
            model = model_names[0] if model_names else 'llama3.2:3b'
        
        print(f"\nProcessing {len(relevant_articles)} articles with {model}...")
        
        extractor = TargetedLLMExtractor(model=model)
        stats = extractor.process_batch(relevant_articles)
        
        stage3_time = time.time() - stage3_start
        
        print(f"\n✅ Stage 3 Complete in {stage3_time:.1f}s")
        print(f"   Articles processed: {stats['processed']}")
        print(f"   Projects extracted: {stats['projects_found']}")
    
    except Exception as e:
        print(f"\n❌ Stage 3 Failed: {e}")
        logger.error(f"Stage 3 failed: {e}", exc_info=True)
        return
    
    # ========================================================================
    # SUMMARY
    # ========================================================================
    total_time = time.time() - start_time
    
    print("\n" + "=" * 70)
    print("🎉 PIPELINE COMPLETE")
    print("=" * 70)
    
    print(f"\n⏱️  Total Time: {total_time:.1f}s")
    print(f"   └─ Stage 1 (Collection): {stage1_time:.1f}s")
    print(f"   └─ Stage 2 (RAG Filter): {stage2_time:.1f}s")
    print(f"   └─ Stage 3 (LLM Extract): {stage3_time:.1f}s")
    
    print(f"\n📊 Results:")
    print(f"   └─ Articles collected: {articles_collected}")
    print(f"   └─ Relevant articles: {len(relevant_articles)}")
    print(f"   └─ Projects extracted: {stats['projects_found']}")
    
    efficiency = (len(relevant_articles) / articles_collected * 100) if articles_collected > 0 else 0
    print(f"\n⚡ Efficiency: {efficiency:.1f}% of articles needed LLM processing")
    print(f"   (Without RAG, would process 100% = {100/max(efficiency,1):.1f}x slower)")
    
    # Show updated stats
    print("\n📊 AFTER PIPELINE:")
    print_stats()
    
    print("\n" + "=" * 70)
    print("NEXT STEPS:")
    print("=" * 70)
    print("1. View results in web UI:")
    print("   streamlit run ui/streamlit_app.py")
    print("\n2. Run pipeline again tomorrow for new articles")
    print("\n3. Check data/chromadb/ for vector database")
    print("=" * 70)


def main():
    """Main entry point"""
    try:
        run_three_stage_pipeline()
        return 0
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        print("Partial progress has been saved")
        return 1
    except Exception as e:
        print(f"\n\n❌ Pipeline failed: {e}")
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())