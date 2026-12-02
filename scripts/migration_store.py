"""Bounded JSON content storage and lossless original-byte archive."""
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath

CHUNK_BYTES = 4 * 1024 * 1024
PACK_BYTES = 12 * 1024 * 1024


def encoded(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = encoded(data)
    with path.open('xb') as f:
        f.write(raw)
    return {'path': path.name, 'sha256': digest(raw)}


def safe(root, relative):
    p = PurePosixPath(relative)
    if p.is_absolute() or '..' in p.parts or '\\' in relative:
        raise ValueError('Onveilig opslagpad: ' + relative)
    q = Path(root) / relative
    if q.is_symlink() or not q.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('Symlink/buiten opslagroot: ' + relative)
    return q


class Store:
    def __init__(self, root):
        from json_pool import Pool
        self.root = Path(root)
        self.pool = Pool(self.root)
        self.blocks = {}
        self.pack = {}
        self.pack_size = 0
        self.file_cache = {}
        self.unique_bytes = 0

    def obj(self, value):
        raw = encoded(self.pool.encode(value))
        sha = digest(raw)
        relative = 'objects/' + sha[:2] + '/' + sha + '.json'
        p = self.root / relative
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('xb') as f:
                f.write(raw)
        return {'path': relative, 'sha256': sha, 'encoding': 'shared-json-v1'}

    def records(self, values, origin=None):
        refs, buf, size = [], [], 0
        for record in values:
            record_size = len(encoded(record))
            if buf and size + record_size > CHUNK_BYTES:
                refs.append(self.obj(buf) | {'count': len(buf)})
                buf, size = [], 0
            buf.append(record)
            size += record_size
        if buf:
            refs.append(self.obj(buf) | {'count': len(buf)})
        return {'count': sum(r['count'] for r in refs), 'parts': refs, 'origin': origin}

    def flush_pack(self):
        if not self.pack:
            return
        raw = encoded({'format': 'gzip-base64-blocks-v1', 'blocks': self.pack})
        sha = digest(raw)
        rel = 'archive/packs/' + sha[:2] + '/' + sha + '.json'
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
        for block in self.pack:
            self.blocks[block] = {'pack': rel, 'pack_sha256': sha, 'size': self.pack[block]['size']}
        self.pack, self.pack_size = {}, 0

    def archive_file(self, path):
        path = Path(path)
        if path.is_symlink() or not path.is_file():
            raise ValueError('Geen regulier bronbestand: ' + str(path))
        before = path.stat()
        if path.suffix.lower() == '.json':
            from json_pool import StreamEncoder
            h = hashlib.sha256()
            with path.open('rb') as f:
                for block in iter(lambda: f.read(CHUNK_BYTES), b''):
                    h.update(block)
            token = StreamEncoder(path, self.pool).run()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError('JSON-bron gewijzigd tijdens lezen')
            return {'sha256': h.hexdigest(), 'size': before.st_size, 'encoding': 'shared-json-v1', 'root': token}
        if path.suffix.lower() in {'.md', '.xml', '.html', '.txt', '.xsd', '.ttl', '.csv'}:
            raw = path.read_bytes()
            try:
                text = raw.decode('utf-8')
            except UnicodeDecodeError:
                text = None
            if text is not None:
                return {'sha256': digest(raw), 'size': len(raw), 'encoding': 'utf8-shared-v1', 'root': self.pool.string(text)}
        full = hashlib.sha256()
        parts = []
        with path.open('rb') as f:
            while True:
                block = f.read(CHUNK_BYTES)
                if not block:
                    break
                full.update(block)
                sha = digest(block)
                parts.append(sha)
                if sha not in self.blocks and sha not in self.pack:
                    content = base64.b64encode(gzip.compress(block, compresslevel=6, mtime=0)).decode('ascii')
                    if self.pack and self.pack_size + len(content) > PACK_BYTES:
                        self.flush_pack()
                    self.pack[sha] = {'size': len(block), 'gzip_base64': content}
                    self.pack_size += len(content) + 128
                    self.unique_bytes += len(block)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise ValueError('Bron gewijzigd tijdens lezen: ' + str(path))
        return {'sha256': full.hexdigest(), 'size': before.st_size, 'parts': parts}

    def finish(self):
        self.flush_pack()
        write_json(self.root / 'archive/index.json', {'format': 'archive-index-v1', 'blocks': self.blocks})
        self.pool.finish()


class Reader:
    def __init__(self, root, progress=None):
        from json_pool import PoolReader
        self.root = Path(root)
        self.pool = PoolReader(root, progress=progress)
        self.block_index = None
        self.pack_path = None
        self.pack = None
        self.verified_packs = set()

    def obj(self, ref):
        raw = safe(self.root, ref['path']).read_bytes()
        if digest(raw) != ref['sha256']:
            raise ValueError('Objecthash wijkt af: ' + ref['path'])
        value = json.loads(raw)
        return self.pool.decode(value) if ref.get('encoding') == 'shared-json-v1' else value

    def records(self, collection):
        count = 0
        for ref in collection['parts']:
            rows = self.obj(ref)
            if not isinstance(rows, list) or len(rows) != ref['count']:
                raise ValueError('Collectiedeel/aantal wijkt af')
            count += len(rows)
            yield from rows
        if count != collection['count']:
            raise ValueError('Collectieaantal wijkt af')

    def block(self, sha):
        if self.block_index is None:
            self.block_index = json.loads((self.root / 'archive/index.json').read_bytes())['blocks']
        entry = self.block_index[sha]
        if self.pack_path != entry['pack']:
            raw = safe(self.root, entry['pack']).read_bytes()
            if digest(raw) != entry['pack_sha256']:
                raise ValueError('Archiefpakkethash wijkt af')
            self.pack = json.loads(raw)['blocks']
            self.pack_path = entry['pack']
            self.verified_packs.add(entry['pack'])
        block = self.pack[sha]
        compressed = base64.b64decode(block['gzip_base64'], validate=True)
        if block['size'] != entry['size'] or block['size'] > CHUNK_BYTES:
            raise ValueError('Onjuiste blokgrootte')
        # Read at most one byte beyond the declared bound to reject decompression bombs.
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            value = stream.read(block['size'] + 1)
        if len(value) != block['size'] or digest(value) != sha:
            raise ValueError('Blokhash/grootte wijkt af')
        return value

    def file_bytes(self, recipe):
        if recipe.get('encoding') == 'shared-json-v1':
            raise ValueError('Genormaliseerde JSON heeft semantisch behoud, geen behoud van opmaakbytes')
        if recipe.get('encoding') == 'utf8-shared-v1':
            raw = self.pool.decode(recipe['root']).encode('utf-8')
            if len(raw) != recipe['size'] or digest(raw) != recipe['sha256']:
                raise ValueError('Tekstbronhash wijkt af')
            yield raw
            return
        full = hashlib.sha256()
        count = 0
        for sha in recipe['parts']:
            value = self.block(sha)
            full.update(value)
            count += len(value)
            yield value
        if full.hexdigest() != recipe['sha256'] or count != recipe['size']:
            raise ValueError('Herstelde bestandshash/grootte wijkt af')

    def file_json(self, recipe):
        if recipe.get('encoding') == 'shared-json-v1':
            return self.pool.decode(recipe['root'])
        return json.loads(b''.join(self.file_bytes(recipe)))
