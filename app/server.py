"""Read-only Wetsverkenner: static UI and bounded same-origin Wetsanalyse proxy."""
import json
import mimetypes
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, parse_qs, urlencode, quote
from urllib.request import urlopen

STATIC = Path(__file__).parent / 'static'
UPSTREAM = os.environ.get('WETSANALYSE_URL', 'http://localhost:8083').rstrip('/')
COLLECTIONS = {'motivation','decision-case','date-changes','reading-models','load-progress','model-views','model-records','details','flow-archive','flow-overview','flows','flow-species','flow-operations','flow-restrictions','flow-issues','flow-relations','standards','flow-sources','filter-options', 'summary', 'manifest', 'elements', 'concepts', 'relations', 'claims', 'sources',
               'issues', 'coverage', 'documents', 'models', 'registers', 'lineage'}
MAX_BYTES = 16 * 1024 * 1024


def upstream_path(raw):
    route = urlsplit(raw)
    if route.path == '/api/analyses':
        return route.path
    parts = route.path.strip('/').split('/')
    if len(parts) != 4 or parts[:2] != ['api', 'analyses'] or parts[3] not in COLLECTIONS:
        raise ValueError('Onbekende API-route')
    query = parse_qs(route.query)
    if set(query) - {'offset', 'limit', 'q', 'kind', 'kinds', 'basis', 'id', 'subject', 'selection', 'route'}:
        raise ValueError('Onbekende zoekparameter')
    if any(len(v) != 1 or len(v[0]) > (20000 if k == 'selection' else 2000) for k,v in query.items()):
        raise ValueError('Ongeldige zoekparameter')
    offset, limit = int(query.get('offset', ['0'])[0]), int(query.get('limit', ['30'])[0])
    if offset < 0 or not 1 <= limit <= 100:
        raise ValueError('Ongeldige paginering')
    return route.path + '?' + urlencode({k: v[0] for k, v in query.items()})


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, mime='application/json; charset=utf-8'):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {'Content-Type': mime, 'Content-Length': str(len(body)),
                     'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer',
                     'Cache-Control': 'no-store',
                     'Content-Security-Policy': "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith('/api/') or path == '/health':
            try:
                target = '/health' if path == '/health' else upstream_path(self.path)
                with urlopen(UPSTREAM + target, timeout=180) as response:
                    body = response.read(MAX_BYTES + 1)
                    if len(body) > MAX_BYTES:
                        raise ValueError('Antwoord te groot; verklein de pagina')
                    payload = json.loads(body)
                    if path == '/health':
                        body = json.dumps({'status': 'ok', 'service': 'wetsverkenner', 'frontend_available': True, 'readonly': True, 'upstream': payload}).encode()
                    return self.send(200, body)
            except HTTPError as exc:
                try:
                    detail = json.loads(exc.read(16384)).get('error')
                except (ValueError, AttributeError):
                    detail = None
                return self.send(exc.code, {'error': detail if isinstance(detail,str) else 'Wetsanalyse kon deze selectie niet leveren.', 'status': exc.code})
            except (URLError, TimeoutError, OSError):
                return self.send(503, {'error': 'Wetsanalyse is niet bereikbaar. Controleer de aparte gegevensservice.'})
            except (ValueError, KeyError):
                return self.send(400, {'error': 'Ongeldige selectie of JSON-invoer.'})
        assets = {'/': 'index.html', '/app.js': 'app.js', '/reader-routes.js': 'reader-routes.js', '/changes-ui.js':'changes-ui.js', '/decision-case-ui.js':'decision-case-ui.js', '/event-ui.js':'event-ui.js', '/selection.js': 'selection.js', '/flow-ui.js': 'flow-ui.js', '/element-reading.js':'element-reading.js', '/detail-ui.js':'detail-ui.js', '/model-ui.js':'model-ui.js', '/style.css': 'style.css'}
        if path not in assets:
            return self.send(404, {'error': 'Onbekende pagina'})
        file = STATIC / assets[path]
        return self.send(200, file.read_bytes(), mimetypes.guess_type(file)[0] + '; charset=utf-8')


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', '8080'))), Handler).serve_forever()
