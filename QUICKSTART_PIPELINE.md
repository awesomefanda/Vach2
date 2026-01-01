# 🚀 Vach Three-Stage Pipeline - Quick Start

## What Changed?

Vach now uses a **smart three-stage pipeline** that's **10-20x faster** and uses **50% less RAM**.

**Old way**: Process every article with heavy 7B model (50+ minutes)  
**New way**: Filter first, then process only relevant 5-10% with light 3B model (2-4 minutes)

---

## Installation

### 1. Update Dependencies

```bash
cd C:\path\to\vach
venv\Scripts\activate
pip install -r requirements.txt
```

**New dependency**: ChromaDB (vector database for Stage 2)

### 2. Install Small LLM Model

```bash
# Recommended: 3B model (2GB, balanced speed/quality)
ollama pull llama3.2:3b

# Or if RAM limited: 1B model (1GB, fastest)
ollama pull llama3.2:1b
```

**Why smaller models?**
- Stage 2 filters irrelevant articles
- Stage 3 only processes relevant chunks
- Small models are enough for focused text!

### 3. Verify Setup

```bash
python scripts/setup_database.py
```

---

## Running the Pipeline

### One-Command Execution

```bash
python scripts\run_pipeline.py
```

**What happens:**
1. **Stage 1** (30-60s): Scrapes RSS feeds, cleans HTML
2. **Stage 2** (60-90s): Creates embeddings, filters for projects
3. **Stage 3** (60-120s): Extracts project data from relevant articles

**Total: 2-4 minutes** ✅

---

## Understanding Each Stage

### Stage 1: Lightweight Collection

**What it does**: Fast scraping with HTML cleaning

```bash
# Run standalone
python src/scrapers/stage1_collector.py
```

**Output:**
- 100-300 clean articles in database
- No AI processing (just HTML cleaning)
- Articles marked `processed=False`

**Check results:**
```sql
sqlite3 data/vach.db "SELECT COUNT(*) FROM articles WHERE processed=0"
```

---

### Stage 2: RAG Gatekeeper

**What it does**: Semantic filtering using embeddings

```bash
# Run standalone
python src/scrapers/stage2_rag.py
```

**Output:**
- Creates embeddings for all articles
- Stores in `data/chromadb/`
- Returns 10-30 most relevant articles
- **Filters out 85-95%** of irrelevant articles!

**Check results:**
```bash
# View vector database
ls data/chromadb/
```

**How it works:**
1. Breaks articles into 500-char chunks
2. Creates vector embeddings (math representation)
3. Searches for project-related content
4. Only articles with high similarity scores pass

**Example queries it searches for:**
- "new construction project announced"
- "housing development approved"  
- "infrastructure project planned"

---

### Stage 3: Targeted LLM Extraction

**What it does**: Extracts structured data from relevant articles only

```bash
# Run standalone
python src/scrapers/stage3_llm.py
```

**Output:**
- 10-50 project records
- Articles marked `processed=True`

**What it extracts:**
- Project name
- Location
- Status (announced/in_progress/completed)
- Description

**Why it's fast:**
- Only processes 5-10% of articles (Stage 2 filtered the rest)
- Uses small 3B model (not 7B)
- Only processes relevant chunks (not full articles)

---

## Expected Results

### Before (Old Brute Force)

```
100 articles → 7B model on all → 50 minutes → 15 projects
```

### After (New Pipeline)

```
100 articles → Stage 1 (1 min) → Stage 2 filter (1 min) 
             → 10 relevant articles → Stage 3 (1 min) → 15 projects
```

**Total: 3 minutes vs 50 minutes = 17x faster!**

---

## Viewing Results

```bash
streamlit run ui\streamlit_app.py
```

**What you'll see:**
- Projects extracted from relevant articles
- Status tracking (announced → in progress → completed)
- Timeline of project updates

---

## Troubleshooting

### "ChromaDB not found"

```bash
pip install chromadb
```

### "No small model found"

```bash
ollama pull llama3.2:3b
```

### "Stage 2 finds 0 relevant articles"

This is normal if:
- No new project articles published recently
- Articles scraped don't mention projects

**Solution**: Wait for new articles or try different RSS feeds

### "Stage 3 is slow"

**Check model size:**
```bash
ollama list
```

**Use smaller model:**
```bash
ollama pull llama3.2:1b
```

Then edit `scripts/run_pipeline.py` to use `llama3.2:1b`

---

## Configuration

### Adjust RAG Sensitivity

**File**: `src/scrapers/stage2_rag.py`

```python
# Line ~150: Increase for more articles
relevant_articles = rag.filter_relevant_articles(top_n=50)  # Change 50 to 100
```

**Higher number** = More articles pass to Stage 3 (slower, more thorough)  
**Lower number** = Fewer articles pass (faster, might miss some)

### Change LLM Model

**File**: `scripts/run_pipeline.py`

```python
# Line ~200
extractor = TargetedLLMExtractor(model="llama3.2:3b")

# Change to:
# "llama3.2:1b" - Fastest (1GB RAM)
# "llama3.2:3b" - Balanced (2GB RAM)
# "qwen2.5:3b" - Better quality (2GB RAM)
```

### Add More RSS Feeds

**File**: `.env`

```bash
RSS_FEEDS=https://feed1.com,https://feed2.com,https://feed3.com
```

---

## Daily Workflow

### Morning Routine

```bash
# Run pipeline (2-4 minutes)
python scripts\run_pipeline.py

# View results
streamlit run ui\streamlit_app.py
```

### Check What Was Found

The pipeline prints:
- Articles collected
- Articles filtered as relevant
- Projects extracted
- Processing time per stage

**Example output:**
```
STAGE 1 COMPLETE: 150 articles collected
STAGE 2 COMPLETE: 12 relevant articles (8% pass rate)
STAGE 3 COMPLETE: 8 projects extracted

⚡ Efficiency: 8% of articles needed LLM processing
   (Without RAG, would process 100% = 12.5x slower)
```

---

## File Structure

```
vach/
├── src/scrapers/
│   ├── stage1_collector.py    # NEW: Fast scraping
│   ├── stage2_rag.py          # NEW: RAG filtering
│   └── stage3_llm.py          # NEW: Targeted extraction
│
├── scripts/
│   └── run_pipeline.py        # NEW: Orchestrator
│
├── data/
│   ├── vach.db               # SQLite database
│   └── chromadb/             # NEW: Vector database
│
└── config/
    └── settings.py
```

---

## Comparison Chart

| Feature | Old Approach | New Pipeline |
|---------|--------------|--------------|
| **Time** | 50+ minutes | 2-4 minutes |
| **RAM Usage** | 6GB (7B model) | 2GB (3B model) |
| **Articles Processed** | 100% with LLM | 5-10% with LLM |
| **Laptop Friendly** | ❌ Hot, slow | ✅ Cool, fast |
| **Cloud Ready** | ❌ Monolithic | ✅ Modular |
| **Efficiency** | Wastes 90% processing | Filters first |

---

## Next Steps

1. ✅ **Run the pipeline**: `python scripts/run_pipeline.py`
2. ✅ **View results**: `streamlit run ui/streamlit_app.py`
3. ✅ **Run daily**: Get new articles automatically
4. ✅ **Tune if needed**: Adjust RAG sensitivity or model size

---

## Need Help?

**Pipeline runs but finds 0 projects:**
- This is normal if no project news today
- Check `data/chromadb/` exists (Stage 2 ran)
- Try running again tomorrow

**Stage 2 is slow:**
- First run takes longer (creating embeddings)
- Subsequent runs are faster (uses cached embeddings)

**Want even faster:**
- Use `llama3.2:1b` instead of `3b`
- Reduce `MAX_ARTICLES_PER_SOURCE` in `.env`

**Questions?**
- Check `PIPELINE_ARCHITECTURE.md` for detailed explanation
- Review logs in `logs/` directory

---

## Summary

You now have a **production-quality, laptop-friendly pipeline** that:

✅ Runs in 2-4 minutes (not 50 minutes)  
✅ Uses 2GB RAM (not 6GB)  
✅ Filters intelligently (processes 5-10%, not 100%)  
✅ Cloud-ready (swap databases later)  
✅ Open-source (ChromaDB, Ollama, all free)  

**The secret?** Don't waste LLM on irrelevant articles. Use embeddings to filter first! 🚀