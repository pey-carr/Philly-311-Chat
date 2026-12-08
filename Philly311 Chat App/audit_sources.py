"""Manually check registered public sources; never takes an arbitrary URL argument."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def registered_urls():
    from service_catalog import FAQS
    faqs = json.loads((ROOT / 'faqs.json').read_text()) + FAQS
    return sorted({source['url'] for faq in faqs for source in faq.get('sources', [])} |
                  {faq['referral']['url'] for faq in faqs if faq.get('referral')})


def check_url(url):
    from server import tls_context
    allowed = {'www.phila.gov', 'atlas.phila.gov', 'vote.phila.gov', 'streetsmartphl.phila.gov',
               'services.arcgis.com', 'www.phillypolice.com', 'www.septa.org', 'philapark.org', 'www.pa.gov'}
    if urlsplit(url).scheme != 'https' or urlsplit(url).hostname not in allowed:
        return {'url': url, 'status': 'not_checked', 'detail': 'Destination is not on the registered audit allowlist.'}
    try:
        # A successful HTTP response proves reachability, not content correctness.
        request = Request(url, headers={'User-Agent': 'Philly311Chat-SourceCheck/1.0', 'Range': 'bytes=0-1023'})
        with urlopen(request, timeout=8, context=tls_context()) as response:
            response.read(1024)
            return {'url': url, 'status': 'reachable', 'http_status': response.status}
    except HTTPError as error:
        code = error.code
        error.close()
        return {'url': url, 'status': 'broken' if code in {404, 410} else 'unverified', 'http_status': code}
    except Exception:
        return {'url': url, 'status': 'unverified', 'detail': 'Could not verify reachability; this is not proof the link is broken.'}


def main():
    urls = registered_urls()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check_url, urls))
    result = {'checked_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'scope': 'HTTP reachability only. This does not review factual accuracy or source freshness.', 'results': results}
    (ROOT / 'source_health.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({status: sum(r['status'] == status for r in results) for status in ['reachable', 'broken', 'unverified', 'not_checked']}))


if __name__ == '__main__':
    main()
