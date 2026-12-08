"""Reviewed, local service catalog. Source URLs are data, never executable actions."""
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DIRECTORY = json.loads((ROOT/'service_directory.json').read_text())['services']
for entry in DIRECTORY:
    url = urlsplit(entry['source'])
    if url.scheme != 'https' or url.hostname != 'www.phila.gov' or url.username or url.password:
        raise ValueError('The reviewed service directory requires official City HTTPS source pages.')
FAQS = [{
    **entry, 'reviewed': entry['reviewed'], 'sources': [{'title': entry['agency'] + ': official guidance', 'url': entry['source']}],
    'suggest_in_chat': entry['scope'] == '311', 'suggestions': [],
    **({'referral': {'agency': entry['agency'], 'label': 'Open official service guidance', 'url': entry['source']}} if entry['scope']=='referral' else {}),
} for entry in DIRECTORY]
TRANSLATIONS = {entry['id']: (entry['title_es'], entry['paragraphs_es']) for entry in DIRECTORY}
