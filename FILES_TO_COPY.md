# Files to Copy from Artifacts

This project includes placeholder files. Copy the listed files from your provided artifacts or templates:

## Database Files
1. src/database/models.py
   - Artifact: "src/database/models.py" 
   
2. src/database/operations.py
   - Artifact: "operations.py file" you shared

## Scraper Files (Three-Stage Pipeline)
3. src/scrapers/stage1_collector.py
   - Artifact: "Stage 1: Lightweight Collector"
   
4. src/scrapers/stage2_rag.py
   - Artifact: "Stage 2: RAG Gatekeeper"
   
5. src/scrapers/stage3_llm.py
   - Artifact: "Stage 3: Targeted LLM Extraction"

## Script Files
6. scripts/setup_database.py
   - Artifact: "scripts/setup_database.py"
   
7. scripts/run_pipeline.py
   - Artifact: "scripts/run_pipeline.py (Three-Stage Orchestrator)"

## UI Files
8. ui/streamlit_app.py
   - Artifact: "ui/streamlit_app.py" (existing)

## Documentation
9. QUICKSTART_PIPELINE.md
   - Artifact: "QUICKSTART_PIPELINE.md"
   
10. PIPELINE_ARCHITECTURE.md
    - Artifact: "PIPELINE_ARCHITECTURE.md"

## After Copying All Files

```bash
# 1. Setup
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 2. Install Ollama model
ollama pull llama3.2:3b

# 3. Initialize database
python scripts/setup_database.py

# 4. Run pipeline
python scripts/run_pipeline.py
```
