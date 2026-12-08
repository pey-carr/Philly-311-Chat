"""Local pilot controls. Counters contain no messages, addresses, or identifiers."""
from collections import deque
from datetime import datetime
import os
import threading
import time
from zoneinfo import ZoneInfo


def setting(name, default, maximum):
    try:
        value = int(os.environ.get(name, default))
        return max(0, min(value, maximum))
    except (TypeError, ValueError):
        return default


class Controls:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = deque(maxlen=5000)
        self.total = self.errors = self.ai_calls = 0
        self.day = None

    def allow_request(self, emergency=False, now=None):
        now = time.monotonic() if now is None else now
        limit = setting('APP_REQUESTS_PER_MINUTE', 120, 5000)
        with self.lock:
            while self.requests and now - self.requests[0] >= 60:
                self.requests.popleft()
            self.total += 1
            if not emergency and len(self.requests) >= limit:
                return False
            self.requests.append(now)
            return True

    def reserve_ai_call(self, day=None):
        day = day or datetime.now(ZoneInfo('America/New_York')).date().isoformat()
        with self.lock:
            if day != self.day:
                self.day, self.ai_calls = day, 0
            if self.ai_calls >= setting('OPENAI_DAILY_CALL_LIMIT', 20, 10000):
                raise ValueError('The optional AI daily call allowance is used up. Prepared FAQs and manual categories still work.')
            self.ai_calls += 1  # Failed attempts also count conservatively.

    def error(self):
        with self.lock:
            self.errors += 1

    def snapshot(self):
        with self.lock:
            today = datetime.now(ZoneInfo('America/New_York')).date().isoformat()
            return {'requests_since_start': self.total, 'errors_since_start': self.errors,
                    'ai_calls_today': self.ai_calls if self.day == today else 0,
                    'ai_daily_call_limit': setting('OPENAI_DAILY_CALL_LIMIT', 20, 10000),
                    'requests_per_minute_limit': setting('APP_REQUESTS_PER_MINUTE', 120, 5000),
                    'storage': 'In-memory aggregate counters only; reset on restart.',
                    'deployment': 'Local development server; not a production hosting setup.'}


CONTROLS = Controls()
