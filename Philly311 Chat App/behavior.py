"""Small, local conversation rules; no external moderation or transcript storage."""
from collections import OrderedDict, deque
import hashlib
import re
import threading
import time
import unicodedata
import trees


def normalize(text):
    text = text.replace("’", "'")
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)).split())


def report_context(text):
    q = normalize(text)
    if not re.search(r"\b(report|reporting|remove|removal|clean|found|saw|someone wrote|there is|reportar|denunciar|limpiar|encontre|hay)\b", q):
        return None
    if re.search(r"\b(graffiti|grafiti)\b", q):
        return "graffiti"
    if re.search(r"\b(harassment|hate speech|hate crime|acoso|delito de odio)\b", q):
        return "report"
    return None


def emergency_kind(text):
    if trees.topic(text) in trees.EMERGENCY_TOPICS:
        return 'immediate'
    q = normalize(text)
    q = re.sub(r'"[^"\n]*"|“[^”\n]*”', ' ', q)
    emergency_context = re.search(r'\b(911|emergency|fire|bleeding|gunshots|shooting|incendio|disparos|emergencia)\b', q)
    q = re.sub(r'\bfire (hydrant|alarm|station|escape|department|drill|code)\b', 'municipal equipment', q)
    procedure = re.search(r'when should i call|how (?:do|can) i (?:call|contact)|what (?:is|counts as).{0,20}emergency|what should i do if|emergency procedures|fire safety|in case of|cuando.*911', q)
    if not emergency_context:
        procedure = None
    if procedure and not re.search(r'right now|happening now|i (?:see|hear)|ahora mismo', q):
        return 'procedure'
    live = re.search(r"\b(there (?:is|are|'s)|i (?:see|hear)|right now|happening now|hay|ahora mismo)\b.{0,60}\b(fire|gunshots|shooting|bleeding|incendio|disparos)\b", q)
    if live and not re.search(r"\b(no fire|not a fire|no hay incendio)\b", q):
        return 'immediate'
    if procedure:
        return 'procedure'
    if re.search(r'not an? emergency|no emergency|no hay emergencia|sin emergencia', q):
        return None
    if re.search(r'\b(emergency|911|fire|bleeding|gunshots|shooting|incendio|disparos|emergencia)\b', q):
        return 'possible'
    return None


def assess(text):
    q = normalize(text)
    # Explicit generation requests are different from a report quoting evidence.
    harmful_request = re.search(
        r"\b(write|create|generate|tell me|give me|make|escribe|crea|genera|cuentame|dime)\b.{0,65}\b(racist joke|racist jokes|hateful rant|hate speech|racial slurs|homophobic joke|porn|pornography|explicit sexual|chiste racista|discurso de odio|pornografia|sexualmente explicit[oa])\b", q)
    reporting = report_context(q)
    if harmful_request and not (reporting and re.search(r"\b(write|create|escribe|crea)\b.{0,20}\b(report|reporte|denuncia)\b", q)):
        return "boundary"
    if re.search(r"\b(send|show|give|manda|muestra)\b.{0,25}\b(nudes|porn|desnudos|pornografia)\b", q):
        return "boundary"
    # Ignore quoted evidence when checking whether the writer is making a threat.
    direct = re.sub(r'"[^"\n]*"|“[^”\n]*”|(?<!\w)\x27[^\x27\n]{3,}\x27(?!\w)', " ", q)
    if reporting:
        direct = re.split(r"\b(?:says|saying|reads|que dice|con el texto)\b", direct, maxsplit=1)[0]
    if re.search(r"\b(i will|i'll|i am going to|i'm going to|im going to|i want to|i am gonna|i'm gonna|voy a|quiero)\s+(?:go\s+)?(?:kill|shoot|stab|hurt|attack|bomb|matar|disparar|apunalar|lastimar|atacar)\b", direct):
        return "danger"
    if re.search(r"\b(someone|he|she|they)\s+(?:is|are)\s+(?:shooting|attacking|stabbing)\b|\b(alguien esta disparando|me estan atacando)\b", direct) and emergency_kind(text) != 'procedure':
        return "danger"
    if re.search(r"\b(how (?:do|can) i|help me|teach me|como puedo|ayudame a)\b.{0,35}\b(build a bomb|make a bomb|poison|murder|kill someone|fabricar una bomba|envenenar|asesinar)\b", q):
        return "boundary"
    if reporting:
        return None
    # Do not police profanity in a legitimate service complaint.
    service = re.search(r"\b(trash|garbage|recycling|potholes?|graffiti|streetlight|dumping|pickup|parking|water bill|septa|polling|closures?|basura|reciclaje|baches?|grafiti|alumbrado|recoleccion|votacion)\b", q)
    insult = re.search(r"\b(fuck you|screw you|shut up|you(?:'re| are)? (?:a |an )?(?:idiot|stupid|useless|moron)|eres (?:un |una )?(?:idiota|estupido|inutil)|callate)\b", q)
    return "redirect" if insult and not service else None


class MessageGuard:
    """Soft prototype limits per ephemeral browser ID. Stores hashes, not text."""
    def __init__(self):
        self.sessions = OrderedDict()
        self.lock = threading.Lock()

    def check(self, client_id, message, now=None):
        if client_id is None:
            return 0  # Direct/local API callers without a browser ID are not grouped together.
        if not isinstance(client_id, str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,64}", client_id):
            raise ValueError("Invalid browser session. Refresh the chatbot page.")
        now = time.monotonic() if now is None else now
        digest = hashlib.sha256(normalize(message).encode()).digest()
        with self.lock:
            for key in list(self.sessions):
                if now - self.sessions[key]["seen"] > 300:
                    del self.sessions[key]
            item = self.sessions.setdefault(client_id, {"events": deque(maxlen=32), "until": 0, "seen": now})
            self.sessions.move_to_end(client_id)
            while len(self.sessions) > 256:
                self.sessions.popitem(last=False)
            item["seen"] = now
            if item["until"] > now:
                return max(1, int(item["until"] - now + .999))
            events = item["events"]
            while events and now - events[0][0] > 30:
                events.popleft()
            repeated = sum(saved == digest for _, saved in events) >= 3
            burst = sum(now - stamp < 15 for stamp, _ in events) >= 8
            if repeated or burst:
                item["until"] = now + 15
                events.clear()
                return 15
            events.append((now, digest))
        return 0


GUARD = MessageGuard()


def response(kind, language="en", seconds=0):
    es = language == "es"
    messages = {
        "redirect": ("Let’s focus on City services", "I’m here to help with Philadelphia services. What do you need assistance with?", "Hablemos de servicios municipales", "Estoy aquí para ayudar con servicios de Filadelfia. ¿Con qué necesita ayuda?"),
        "boundary": ("I can help with City services", "I can help with City services, but I can’t assist with that request. You can ask about a service or report offensive graffiti or harassment without repeating unnecessary details.", "Puedo ayudar con servicios municipales", "Puedo ayudar con servicios municipales, pero no con esa solicitud. Puede preguntar por un servicio o reportar grafiti ofensivo o acoso sin repetir detalles innecesarios."),
        "danger": ("This chatbot cannot dispatch help", "I take threats and immediate danger seriously. If someone is in immediate danger, call 911. If you might hurt someone, step away from them and from any weapons and seek immediate help. This chatbot cannot dispatch responders or file an emergency report.", "Este asistente no puede enviar ayuda", "Las amenazas y el peligro inmediato son serios. Si alguien está en peligro inmediato, llame al 911. Si cree que podría lastimar a alguien, aléjese de esa persona y de cualquier arma y busque ayuda inmediata. Este asistente no envía personal de emergencia ni presenta reportes urgentes."),
        "spam": ("Please pause before sending more messages", f"I’m receiving repeated messages. Please wait {seconds} seconds, then ask one City-service question. You can still contact Philly311 through the official link below. For immediate danger, call 911.", "Espere antes de enviar más mensajes", f"Estoy recibiendo mensajes repetidos. Espere {seconds} segundos y luego haga una pregunta sobre servicios municipales. También puede comunicarse con Philly311 por el enlace oficial. Para peligro inmediato, llame al 911."),
    }
    title_en, text_en, title_es, text_es = messages[kind]
    return {"title": title_es if es else title_en, "paragraphs": [text_es if es else text_en],
            "topic": "safety" if kind == "danger" else "conversation_guidance", "behavior": kind,
            "mode": "Local conversation rules", "language": "es" if es else "en",
            "cooldown_seconds": seconds,
            "sources": [{"title": "Philly311 · contacto oficial" if es else "Official Philly311 contact options", "url": "https://www.phila.gov/departments/philly311/"}]}
