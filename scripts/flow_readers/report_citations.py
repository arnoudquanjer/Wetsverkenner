"""Read explicit Markdown citations without assigning evidence by title."""
from collections import defaultdict
import re
from urllib.parse import urlsplit

FIELDS = ('Grondslag', 'Grondslag en bewijs', 'Bewijs')
LINK = re.compile(r'\[([^\[\]\n]+)\]\((https?://[^\s<>()]+)\)')
BWB = re.compile(r'/(BWBR\d+)/(\d{4}-\d{2}-\d{2})(?:/0)?/?')
LOCATOR = re.compile(r'\bartikel\s+([^\s,;]+)(?:\s+lid\s+([^\s,;]+))?(?:\s+(?:onder|onderdeel)\s+([^\s,;]+))?$', re.I)


def safe_url(url):
    try:
        parts = urlsplit(url)
        if (parts.scheme in ('http', 'https') and parts.hostname and not parts.username
                and not parts.password and '\\' not in url):
            return parts
    except ValueError:
        pass
    return None


def version_identity(url):
    parts = safe_url(url)
    if not parts:
        return None
    if parts.netloc.lower() == 'wetten.overheid.nl' and not parts.query and not parts.fragment:
        match = BWB.fullmatch(parts.path)
        if match:
            return ('bwb-version', *match.groups())
    return ('url', url)


def index_citations(rows, laws, sources):
    """Match version URLs and exact locators; keep unmatched report URLs as supplied."""
    instruments = defaultdict(set)
    for law in laws:
        identity = version_identity(law.get('official_url') or '')
        if identity:
            instruments[identity].add(law['id'])

    passages = defaultdict(set)
    for source in sources:
        key = (source.get('law_id'), source.get('article'),
               source.get('paragraph') or None, source.get('item') or None)
        if source.get('excerpt'):
            passages[key].add(source['id'])

    citations = {}
    for row in rows:
        matches = {}
        for field in FIELDS:
            value = row.get('fields', {}).get(field)
            if not isinstance(value, str):
                continue
            for label, url in LINK.findall(value):
                identity = version_identity(url)
                if not identity:
                    continue
                ids = instruments.get(identity, set())
                law_id = next(iter(ids)) if len(ids) == 1 else None
                locator = LOCATOR.search(label)
                refs = passages.get((law_id, *locator.groups()), set()) if law_id and locator else set()
                matches[label, url] = {'label': label, 'url': url, 'instrument_id': law_id,
                                       'source_id': next(iter(refs)) if len(refs) == 1 else None}
        if matches:
            citations[row['id']] = list(matches.values())
    return citations
