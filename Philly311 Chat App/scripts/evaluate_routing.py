"""Synthetic evaluation examples kept separate from the retrieval corpus."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from unittest.mock import patch
parser=argparse.ArgumentParser()
parser.add_argument('--model',action='store_true')
args=parser.parse_args()
if args.model: server.SEARCH.warm()
rows=[]
# Never invoke optional hosted classification while evaluating local routing.
with patch.object(server,'ai_classify',return_value=None):
 for question, expected in json.loads((server.ROOT/'tests/routing_evaluation.json').read_text()):
    start=time.perf_counter()
    result=server.answer(question)
    choices=[c['id'] for c in result.get('clarification_choices',[])]
    outcome='direct' if result['topic']==expected else 'clarification_contains_target' if expected in choices else 'fallback' if result['topic']=='unknown' else 'wrong_route'
    rows.append({'question':question,'expected':expected,'actual':result['topic'],'choices':choices,'outcome':outcome,'milliseconds':round((time.perf_counter()-start)*1000)})
report={'synthetic_examples':len(rows),'backend':server.SEARCH.status(),'counts':{k:sum(r['outcome']==k for r in rows) for k in ['direct','clarification_contains_target','fallback','wrong_route']},'results':rows}
print(json.dumps(report,indent=2))
