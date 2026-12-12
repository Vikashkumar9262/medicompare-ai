"""Keyless search for research leads; never fetch or resolve result URLs."""
import os
from urllib.parse import urlsplit


def enabled():
    return os.getenv('WEB_SEARCH_PROVIDER', '').strip().lower() == 'ddgs'


def search(query):
    from ddgs import DDGS
    # Explicit backends avoid ambiguous relative links from auto selection.
    backends = os.getenv('DDGS_BACKENDS', 'duckduckgo,bing').split(',')
    for backend in backends[:3]:
        backend = backend.strip()
        if not backend:
            continue
        try:
            items = DDGS(timeout=10).text(query[:350], region='in-en', max_results=8, backend=backend)
        except Exception:
            continue
        results, seen = [], set()
        for item in items or []:
            if not isinstance(item, dict):
                continue
            url = item.get('href')
            if not isinstance(url, str) or any(c.isspace() for c in url):
                continue
            try:
                parsed = urlsplit(url)
                if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
                    continue
            except ValueError:
                continue
            if parsed.path.startswith('/go/v1/') or url in seen:
                continue
            seen.add(url)
            results.append({'title': str(item.get('title', ''))[:300], 'snippet': str(item.get('body', ''))[:700], 'url': url, 'domain': parsed.hostname, 'provider': 'ddgs:' + backend})
        if results:
            return results
    return []
