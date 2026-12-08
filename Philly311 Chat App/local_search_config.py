"""Pinned public multilingual model; model updates are an explicit setup action."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent
MODEL_ID = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
MODEL_REVISION = 'e8f8c211226b894fcb81acc59f3b34ba3efd5f42'
MODEL_DIR = ROOT / '.local-search' / 'model'
