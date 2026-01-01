import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import init_database
from config.logging_config import get_logger

logger = get_logger(__name__)

def main():
    print("🗄️  Initializing Vach database...")
    try:
        success = init_database()
        if success:
            print("\n✅ Database initialized successfully!")
            print("\nNext step: Run the pipeline")
            print("  python scripts/run_pipeline.py")
            return 0
        else:
            print("\n❌ Database initialization failed")
            return 1
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())