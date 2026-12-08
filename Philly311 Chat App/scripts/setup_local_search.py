"""Download only data/config/safetensors for the pinned public model. No queries."""
import json
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from local_search_config import MODEL_ID, MODEL_REVISION, MODEL_DIR
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['HF_HUB_DISABLE_XET'] = '1'
from huggingface_hub import snapshot_download

print('Downloading the pinned multilingual search model. No chat data is uploaded.', flush=True)
snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION, local_dir=str(MODEL_DIR),
                  allow_patterns=['model.safetensors', 'config.json', 'modules.json', 'sentence_bert_config.json',
                                  'config_sentence_transformers.json', 'tokenizer.json', 'tokenizer_config.json',
                                  'special_tokens_map.json', 'sentencepiece.bpe.model', 'vocab.txt',
                                  '1_Pooling/config.json', 'README.md', 'LICENSE'], max_workers=2)
(MODEL_DIR.parent / 'model-manifest.json').write_text(json.dumps({'model': MODEL_ID, 'revision': MODEL_REVISION,
    'purpose': 'Local sentence similarity only. No generated answers or remote inference.'}, indent=2)+'\n')
print('Local model ready. Restart Philly 311 Chat to enable it.', flush=True)
