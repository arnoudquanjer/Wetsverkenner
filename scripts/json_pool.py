"""Lossless semantic JSON normalization: shared strings, fieldsets and values."""
import collections
import base64
import gzip
import io
import hashlib
import json
from pathlib import Path
from migration_store import encoded, digest, safe


def compact(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def checked_payload(raw, sha):
    container=json.loads(raw)
    if isinstance(container,dict) and container.get('encoding')=='gzip-base64-json-v1':
        if container['size']>64*1024*1024 or container['sha256']!=sha:
            raise ValueError('Ongeldige gecomprimeerde poolgrootte/hash')
        compressed=base64.b64decode(container['payload'],validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            raw=stream.read(container['size']+1)
        if len(raw)!=container['size']:raise ValueError('Poolgrootte wijkt af')
    if digest(raw)!=sha:raise ValueError('Poolpakkethash wijkt af')
    return raw


class Pool:
    def __init__(self, root):
        self.root = Path(root)
        self.entries, self.schemas, self.pending = {}, {}, {}
        self.pending_size = 0
        self.original_values = 0
        self.shared_values = 0

    def intern(self, value):
        raw = encoded(value)
        full = digest(raw)
        key = full[:24]
        if key in self.entries:
            if self.entries[key]['sha256'] != full:
                raise ValueError('Pool-ID-collision')
            self.shared_values += 1
            return {'r': key}
        self.entries[key] = {'sha256': full, 'pack': None}
        self.pending[key] = value
        self.pending_size += len(raw) + 32
        self.original_values += 1
        if self.pending_size > 4 * 1024 * 1024:
            self.flush()
        return {'r': key}

    def object(self, pairs):
        claim_fields = ('id', 'subject_id', 'field', 'value')
        evidence_fields = ('basis', 'source_refs', 'reasoning', 'status', 'uncertainty', 'alternative')
        if all(k in pairs for k in claim_fields + evidence_fields):
            evidence = self.object({k: pairs[k] for k in evidence_fields})
            extras = self.object({k: v for k, v in pairs.items() if k not in claim_fields + evidence_fields})
            return self.intern({'c': [pairs[k] for k in claim_fields] + [evidence, extras]})
        keys = sorted(pairs)
        schema = digest(encoded(keys))[:24]
        if schema in self.schemas and self.schemas[schema] != keys:
            raise ValueError('Veldset-ID-collision')
        self.schemas[schema] = keys
        return self.intern({'o': [schema] + [pairs[k] for k in keys]})

    def array(self, values):
        value = values
        return self.intern(value) if len(encoded(value)) >= 96 else value

    def string(self, value):
        if len(value) > 65536:
            return self.intern({'s': [self.string(value[i:i+65536]) for i in range(0, len(value), 65536)]})
        return self.intern(value) if len(value.encode('utf-8')) >= 64 else value

    def encode(self, value):
        if isinstance(value, dict):
            return self.object({k: self.encode(v) for k, v in value.items()})
        if isinstance(value, list):
            return self.array([self.encode(v) for v in value])
        if isinstance(value, str):
            return self.string(value)
        return value

    def flush(self):
        if not self.pending:
            return
        raw = encoded(self.pending)
        sha = digest(raw)
        relative = 'pool/packs/' + sha[:2] + '/' + sha + '.json'
        p = self.root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
        for key in self.pending:
            self.entries[key]['pack'] = relative
        self.pending, self.pending_size = {}, 0

    def finish(self):
        self.flush()
        p = self.root / 'pool/index.json'
        p.parent.mkdir(parents=True, exist_ok=True)
        parts = {}
        for label, mapping in [('entries', self.entries), ('fieldsets', self.schemas)]:
            buckets = {}
            for key, value in mapping.items():
                buckets.setdefault(key[:2], {})[key] = value
            descriptors = []
            for prefix, values in sorted(buckets.items()):
                raw = encoded(values); sha = digest(raw)
                relative = 'pool/index/' + label + '/' + prefix + '-' + sha + '.json'
                q = self.root / relative;q.parent.mkdir(parents=True, exist_ok=True)
                if not q.exists():q.write_bytes(raw)
                descriptors.append({'path':relative,'sha256':sha})
            parts[label] = descriptors
        p.write_bytes(encoded({'format': 'shared-json-v1', 'index_parts':parts,
                              'unique_values': self.original_values, 'reused_values': self.shared_values}))


class PoolReader:
    def __init__(self, root, progress=None):
        self.root = Path(root)
        d = json.loads((self.root / 'pool/index.json').read_bytes())
        if 'index_parts' in d:
            mappings={};done=0;total=sum(len(refs) for refs in d['index_parts'].values())
            for label, refs in d['index_parts'].items():
                values={}
                for ref in refs:
                    raw=checked_payload(safe(self.root,ref['path']).read_bytes(),ref['sha256'])
                    part=json.loads(raw)
                    if set(values)&set(part):raise ValueError('Dubbele poolindex-ID')
                    values.update(part)
                    done+=1
                    if progress:progress(done,total)
                mappings[label]=values
            self.entries,self.schemas=mappings['entries'],mappings['fieldsets']
        else:
            self.entries, self.schemas = d['entries'], d['fieldsets']
        for key, fields in self.schemas.items():
            if not isinstance(fields,list) or any(not isinstance(x,str) for x in fields) or fields!=sorted(set(fields)) or digest(encoded(fields))[:24]!=key:
                raise ValueError('Veldsetinhoud/hash wijkt af')
        self.packs = collections.OrderedDict()
        self.node_cache = collections.OrderedDict()
        self.comparisons = {}

    def entry(self, key):
        if key in self.node_cache:
            self.node_cache.move_to_end(key)
            return self.node_cache[key]
        entry = self.entries[key]
        path = entry['pack']
        if path not in self.packs:
            raw = checked_payload(safe(self.root, path).read_bytes(),Path(path).stem)
            self.packs[path] = json.loads(raw)
            if len(self.packs) > 32:
                self.packs.popitem(last=False)
        self.packs.move_to_end(path)
        value = self.packs[path][key]
        if digest(encoded(value)) != entry['sha256'] or entry['sha256'][:24] != key:
            raise ValueError('Poolwaardehash wijkt af')
        self.node_cache[key]=value
        if len(self.node_cache)>100000:
            self.node_cache.popitem(last=False)
        return value

    def decode(self, value):
        if isinstance(value, dict):
            if set(value) == {'r'}:
                return self.decode(self.entry(value['r']))
            if set(value) == {'o'}:
                vector = value['o']; keys = self.schemas[vector[0]]
                if len(keys) != len(vector) - 1:
                    raise ValueError('Veldsetlengte wijkt af')
                return {k: self.decode(v) for k, v in zip(keys, vector[1:])}
            if set(value) == {'s'}:
                return ''.join(self.decode(v) for v in value['s'])
            if set(value) == {'c'}:
                parts = value['c']
                record = self.decode(parts[5])
                record.update(self.decode(parts[4]))
                record.update({k: self.decode(v) for k, v in zip(('id','subject_id','field','value'), parts[:4])})
                return record
            raise ValueError('Onbekend pooltoken')
        if isinstance(value, list):
            return [self.decode(v) for v in value]
        return value

    def compare(self, token, original):
        """Compare against independently stdlib-parsed input without expanding a second tree."""
        if isinstance(token, dict):
            if set(token) == {'r'}:
                if isinstance(original,(list,dict)) and len(original)>=64:
                    fingerprint=digest(compact(original))
                    if token['r'] in self.comparisons:
                        return fingerprint==self.comparisons[token['r']]
                    valid=self.compare(self.entry(token['r']),original)
                    if valid:self.comparisons[token['r']]=fingerprint
                    return valid
                return self.compare(self.entry(token['r']), original)
            if set(token) == {'o'}:
                vector = token['o']; keys = self.schemas[vector[0]]
                if not isinstance(original, dict) or keys != sorted(original) or len(keys) != len(vector) - 1:
                    return False
                return all(self.compare(t, original[k]) for k, t in zip(keys, vector[1:]))
            if set(token) == {'c'}:
                fields = ('id','subject_id','field','value')
                evidence = ('basis','source_refs','reasoning','status','uncertainty','alternative')
                if not isinstance(original, dict) or any(k not in original for k in fields + evidence):
                    return False
                parts = token['c']
                return all(self.compare(t, original[k]) for k,t in zip(fields,parts[:4])) and self.compare(
                    parts[4],{k:original[k] for k in evidence}) and self.compare(
                    parts[5],{k:v for k,v in original.items() if k not in fields+evidence})
            if set(token) == {'s'}:
                return isinstance(original,str) and self.decode(token) == original
            return False
        if isinstance(token, list):
            return isinstance(original, list) and len(token) == len(original) and all(
                self.compare(t,v) for t,v in zip(token,original))
        return type(token) is type(original) and token == original


class StreamEncoder:
    """Use stdlib scalar decoding, without loading a large JSON container in memory."""
    def __init__(self, path, pool):
        self.f = Path(path).open('r', encoding='utf-8-sig')
        self.pool = pool
        self.buf, self.pos, self.eof = '', 0, False
        self.decoder = json.JSONDecoder()

    def peek(self):
        while True:
            while self.pos < len(self.buf) and self.buf[self.pos].isspace():
                self.pos += 1
            if self.pos < len(self.buf):
                return self.buf[self.pos]
            chunk = self.f.read(1024 * 1024)
            self.buf, self.pos = chunk, 0
            if not chunk:
                self.eof = True
                return ''

    def scalar(self):
        self.peek()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buf, self.pos)
                if (end == len(self.buf) or (not isinstance(value, str) and self.buf[end:end+1] not in ',]} \t\r\n')) and not self.eof:
                    chunk = self.f.read(1024 * 1024)
                    if chunk:
                        self.buf = self.buf[self.pos:] + chunk
                        self.pos = 0
                        continue
                    self.eof = True
                self.pos = end
                return value
            except json.JSONDecodeError:
                chunk = self.f.read(1024 * 1024)
                if not chunk:
                    raise
                self.buf = self.buf[self.pos:] + chunk
                self.pos = 0

    def value(self):
        c = self.peek()
        if c == '{':
            self.pos += 1
            values = {}
            if self.peek() != '}':
                while True:
                    key = self.scalar()
                    if not isinstance(key, str) or key in values or self.peek() != ':':
                        raise ValueError('Ongeldige/dubbele JSON-objectsleutel')
                    self.pos += 1
                    values[key] = self.value()
                    c = self.peek(); self.pos += 1
                    if c == '}':
                        break
                    if c != ',':
                        raise ValueError('Verwacht komma in object')
            else:
                self.pos += 1
            return self.pool.object(values)
        if c == '[':
            self.pos += 1
            values = []
            if self.peek() != ']':
                while True:
                    values.append(self.value())
                    c = self.peek(); self.pos += 1
                    if c == ']':
                        break
                    if c != ',':
                        raise ValueError('Verwacht komma in array')
            else:
                self.pos += 1
            return self.pool.array(values)
        value = self.scalar()
        return self.pool.string(value) if isinstance(value, str) else value

    def run(self):
        try:
            value = self.value()
            if self.peek():
                raise ValueError('Extra inhoud achter JSON')
            return value
        finally:
            self.f.close()
