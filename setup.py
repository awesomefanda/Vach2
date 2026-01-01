"""Setup configuration for Vach"""

from setuptools import setup, find_packages
from pathlib import Path

readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="vach",
    version="2.0.0",
    description="Three-stage pipeline for civic project tracking",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.31.0",
        "beautifulsoup4>=4.12.3",
        "feedparser>=6.0.11",
        "newspaper3k>=0.2.8",
        "sqlalchemy>=2.0.25",
        "ollama>=0.1.6",
        "chromadb>=0.4.22",
        "streamlit>=1.30.0",
        "plotly>=5.18.0",
        "python-dotenv>=1.0.1",
        "pandas>=2.1.4",
        "tenacity>=8.2.3",
    ],
    entry_points={
        "console_scripts": [
            "vach-pipeline=scripts.run_pipeline:main",
        ],
    },
)
