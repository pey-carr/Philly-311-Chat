"""Private local retrieval: reviewed records in, topic IDs or questions out.

No generated factual answers, user-query persistence, automatic web fetches, or
remote model code. Similarity scores are ranking signals, not probabilities.
"""
from collections import Counter
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import threading
from pathlib import Path
from intent_matching import normalize
from local_search_config import MODEL_DIR, MODEL_ID, MODEL_REVISION

STOP = set('a an the is are was were be been being i me my we our you your it its this that those these what which who when where how why can could would should do does did have has had for to from on in of at with and or not no please help need want get find about tell some someone somebody el la los las un una unos unas mi mis su sus que cual como cuando donde por para de del al en con y o es esta estan tengo necesito quiero favor'.split())
ALIASES = {
 'collection': ('regular household trash recycling pickup day schedule put bins out', 'dia horario recoleccion basura reciclaje'),
 'missed': ('garbage recycling skipped collection not emptied rubbish left behind pickup missed', 'basura reciclaje no recogieron omitida'),
 'pothole': ('pothole crater hole in asphalt roadway street surface road damage', 'bache hoyo agujero calle asfalto dano'),
 'graffiti': ('unwanted writing spray paint tagged wall house vandalism removal', 'grafiti pintura aerosol pared vandalismo'),
 'dumping': ('illegal dumping dumped garbage debris someone abandoned rubbish tires alley', 'vertido ilegal basura escombros callejon'),
 'streetlight': ('outdoor public streetlight lamp post block dark flickering bulb outage', 'alumbrado farola luz poste calle apagada'),
 'vehicle': ('abandoned vehicle car left parked weeks missing plates', 'vehiculo auto coche abandonado semanas matricula'),
 'bulk': ('bulky furniture couch sofa mattress dresser bedframe disposal collection appointment', 'muebles colchon sofa sillon recoleccion voluminosos'),
 'closures': ('published planned road street lane closure permits detours dates nearby construction', 'permisos cierres calles desvio obras cerca fechas'),
 'police': ('local police district precinct station service area lookup', 'distrito comisaria policia zona'),
 'sanitation': ('sanitation district collection zone service area', 'distrito zona saneamiento recoleccion'),
 'tracking': ('existing 311 service request case update progress status followup closed unresolved', 'solicitud caso reporte estado seguimiento cerrado sin resolver'),
 'trees': ('routine street tree pruning dead tree stump trimming maintenance property responsibility', 'arbol poda mantenimiento tocon arbol muerto propiedad'),
 'li_offices': ('licenses inspections district office building inspector code permit violation contact', 'licencias inspecciones oficina distrito permiso infraccion'),
 'rental_license': ('rental landlord renting residential property license apply renew permission', 'licencia alquiler arrendador renovar solicitud'),
 'permit_appointment': ('permit license center appointment reserve visit QLESS', 'centro permisos licencias cita reservar'),
 'polling': ('assigned polling place voting location where cast ballot election precinct', 'lugar sitio centro votacion donde votar'),
 'elections': ('voter registration register election mail ballot absentee election dates results', 'registro electoral elecciones boleta correo resultados'),
 'parking': ('parking authority ticket citation fine payment dispute appeal PPA', 'multa infraccion estacionamiento pagar apelar'),
 'transit': ('SEPTA transit bus subway train trolley routes arrivals fare public transportation', 'transporte SEPTA autobus metro tren tranvia rutas tarifa'),
 'waterbill': ('water utility bill invoice charges payment dispute customer account', 'factura agua cargos pagar cuenta'),
 'holiday': ('holiday changes trash recycling pickup collection delay', 'feriado cambios retraso basura reciclaje'),
 'language': ('interpreter language assistance translation English Spanish', 'interprete traductor idioma ingles espanol'),
}
EXCLUDED = {'tree_emergency','tree_wires','services','contact','report','household_light'}


def tokens(text):
    return [word for word in normalize(text).split() if word not in STOP and len(word)>1 and not word.isdigit()]


class LocalSearch:
    def __init__(self, entries, translations=None, mode=None):
        self.entries = {e['id']: e for e in entries}
        self.mode = mode or os.environ.get('PHILLY311_SEARCH_MODE', 'auto')
        self.lock = threading.Lock()
        self.ready = False
        self.loading = False
        self.failed = False
        self.model = None
        self.vectors = None
        self.doc_ids, self.docs, self.lex_docs, self.title_docs = [], [], [], []
        translations = translations or {}
        for entry in entries:
            topic = entry['id']
            if topic in EXCLUDED or not entry.get('searchable', True): continue
            alias = ALIASES.get(topic, ('',''))
            es_title, es_paragraphs = translations.get(topic, ('',[]))
            for title, terms, paragraphs in [
                (entry['title'], entry.get('search_en',alias[0]),entry['paragraphs']),
                (es_title,entry.get('search_es',alias[1]),es_paragraphs),
            ]:
                if not title: continue
                self.doc_ids.append(topic)
                self.docs.append(title+'. '+terms+'. '+(paragraphs[0] if paragraphs else ''))
                self.lex_docs.append(set(tokens(title+' '+terms)))
                self.title_docs.append(set(tokens(title)) - {'report','request','find','official','guidance','service','information','help','city','property'})
        df = Counter(word for doc in self.lex_docs for word in doc)
        self.idf = {word: math.log(1+len(self.docs)/(1+frequency))+1 for word,frequency in df.items()}
        self.vocab = set(df)

    def status(self):
        return {'backend': 'local_multilingual_model' if self.ready else 'local_keyword_search',
                'model_ready': self.ready, 'model_loading': self.loading, 'model_unavailable': self.failed,
                'model_installed': (MODEL_DIR/'model.safetensors').exists(),
                'directory_services': len(self.entries), 'query_storage': 'None. Queries and rankings are not written to disk.'}

    def warm(self):
        if self.ready or self.loading or self.mode == 'lexical': return
        if not (MODEL_DIR/'model.safetensors').exists() or not importlib.util.find_spec('sentence_transformers'): return
        with self.lock:
            if self.ready: return
            self.loading = True
            try:
                os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
                os.environ['HF_HUB_OFFLINE']='1'
                os.environ['TRANSFORMERS_OFFLINE']='1'
                os.environ['TOKENIZERS_PARALLELISM']='false'
                import torch
                import numpy as np
                from sentence_transformers import SentenceTransformer
                torch.set_num_threads(2)
                model = SentenceTransformer(str(MODEL_DIR),device='cpu',local_files_only=True,
                    trust_remote_code=False,model_kwargs={'use_safetensors':True})
                fingerprint=hashlib.sha256(json.dumps([MODEL_ID,MODEL_REVISION,self.docs],ensure_ascii=False).encode()).hexdigest()
                cache=MODEL_DIR.parent/'catalog-vectors.npz'
                vectors=None
                if cache.exists():
                    try:
                        with np.load(cache,allow_pickle=False) as saved:
                            if saved['fingerprint'].item()==fingerprint: vectors=saved['vectors']
                    except (OSError,ValueError,KeyError): pass
                if vectors is None:
                    vectors=model.encode(self.docs,normalize_embeddings=True,show_progress_bar=False,batch_size=24)
                    np.savez(cache,vectors=vectors,fingerprint=fingerprint)
                self.model,self.vectors=model,vectors
                self.ready=True
            except Exception:
                self.failed=True  # No exception strings containing filesystem/provider data in UI.
            finally:
                self.loading=False

    def rank(self, question):
        words=set(tokens(question))
        if not words: return []
        # Conservative typo correction of unknown words; never change emergency routing.
        corrected=set(words)
        for word in words-self.vocab:
            if len(word)>=5:
                close=difflib.get_close_matches(word,self.vocab,n=2,cutoff=.89)
                if len(close)==1: corrected.add(close[0])
        total=sum(self.idf.get(w,3) for w in corrected) or 1
        semantic=None
        if self.ready:
            with self.lock:
                query=self.model.encode([question],normalize_embeddings=True,show_progress_bar=False)
                semantic=(self.vectors @ query[0]).tolist()
        ranked={}
        for index, doc in enumerate(self.lex_docs):
            shared=corrected & doc
            coverage=sum(self.idf[w] for w in shared)/total
            lex=coverage * min(1,len(shared)/2)
            sem=max(0,float(semantic[index])) if semantic is not None else 0
            score=(.78*sem+.22*lex) if semantic is not None else lex
            item={'id':self.doc_ids[index],'score':score,'semantic':sem,'lexical':lex,'shared':len(shared)}
            if score>ranked.get(item['id'],{}).get('score',-1): ranked[item['id']]=item
        return sorted(ranked.values(),key=lambda x:(-x['score'],x['id']))

    def decision(self, question, known='unknown'):
        ranked=self.rank(question)
        if not ranked: return {'action':'none','candidates':[]}
        best=ranked[0]; gap=best['score']-(ranked[1]['score'] if len(ranked)>1 else 0)
        strong=(best['semantic']>=.73 and gap>=.12) if self.ready else False
        strong=strong or (best['lexical']>=.86 and best['shared']>=2 and gap>=.12)
        if self.ready: strong=strong or (best['semantic']>=.60 and best['lexical']>=.65 and gap>=.12)
        if strong: return {'action':'answer','topic':best['id'],'candidates':ranked[:3]}
        floor=.43 if self.ready else .32
        query_words=set(tokens(question))
        title_counts=Counter(word for doc in self.title_docs for word in doc)
        anchors={self.doc_ids[index] for index,doc in enumerate(self.title_docs)
                 if any(len(word)>=4 and title_counts[word]<=2 for word in query_words & doc)}
        # A distinctive title word can justify asking a question, never an answer.
        choices=[item for item in ranked[:3] if (item['score']>=floor or
                 (item['id'] in anchors and item['semantic']>=.30)) and best['score']-item['score']<=.18]
        return {'action':'clarify' if choices else 'none','candidates':choices}


def ambiguity(question, previous=None):
    text=normalize(question)
    if re.search(r'\b(light|lights|lamp|luz|luces)\b',text) and not re.search(r'\b(street|block|traffic|signal|intersection|pole|outdoor|porch|kitchen|bedroom|home|inside|house|poste|semaforo|farola|casa|interior)\b',text):
        return ['streetlight','traffic_signal','household_light']
    if re.fullmatch(r'(?:i |we )?(?:have |need help with |have a |have an? )?(?:trash|garbage|rubbish|recycling|basura|reciclaje)(?: problem| issue| help)?',text):
        return ['collection','missed','dumping']
    if re.fullmatch(r'(?:i |we )?(?:need|want|require) (?:a |an? )?(?:permit|license|licence)',text):
        return ['li_offices','rental_license','permit_appointment']
    if re.fullmatch(r'(?:i |we )?(?:got|have|need help with) (?:a |an? )?ticket',text):
        return ['parking','tracking','transit']
    return []
