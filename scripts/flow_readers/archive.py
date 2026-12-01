"""Read the selected stand's preserved JSON/text/binary recipes, without a vault.

Normalized JSON retains values and recorded original SHA/size, not whitespace.
source_identity/source_size expose that recorded identity explicitly. They do
not claim to recompute the unavailable original JSON formatting bytes. Text and
binary bytes are reconstructed and hash-checked by migration_store.Reader.
"""
import json
from pathlib import PurePosixPath
from migration_store import digest, encoded


class SourceBytes(bytes):
    def __new__(cls, raw, path, recipe):
        value = super().__new__(cls, raw)
        value.source_path = path
        value.original_sha256 = recipe['sha256']
        value.original_size = recipe['size']
        value.normalized_json = recipe.get('encoding') == 'shared-json-v1'
        return value


def source_identity(value):
    return value.original_sha256 if isinstance(value,SourceBytes) else digest(value)


def source_size(value):
    return value.original_size if isinstance(value,SourceBytes) else len(value)


def source_identity_at(root, path):
    artifact=(root/path).resolve()
    if hasattr(artifact,'original_identity'):
        return artifact.original_identity()
    return digest(artifact.read_bytes())


class Archive:
    def __init__(self, reader, files):
        self.reader = reader
        self.files = {row['path']:row for row in files}
        if len(self.files) != len(files):
            raise ValueError('Dubbele archiefidentiteit')
        self.used = {}
        self.cache = {}
    def root(self):
        return ArchivePath(self,'')
    def bytes(self, path):
        if path not in self.cache:
            recipe = self.files[path]
            if recipe.get('encoding') == 'shared-json-v1':
                raw = encoded(self.reader.file_json(recipe))
            else:
                raw = b''.join(self.reader.file_bytes(recipe))
            self.cache[path] = SourceBytes(raw,path,recipe)
            self.used[path] = {'sha256':recipe['sha256'],'size':recipe['size'],
                'verification':'semantic-json-and-recorded-original-identity' if recipe.get('encoding')=='shared-json-v1' else 'reconstructed-bytes-sha256'}
        return self.cache[path]


class ArchivePath:
    def __init__(self, archive, path):
        p=PurePosixPath(path)
        if p.is_absolute() or '..' in p.parts or '\\' in path:
            raise ValueError('Bronpad buiten de geselecteerde analysestand')
        self.archive,self.path=archive, '' if str(p)=='.' else str(p)
    def __truediv__(self, child):
        return ArchivePath(self.archive,str(PurePosixPath(self.path)/child))
    def __str__(self):return self.path
    def resolve(self):return self
    def is_relative_to(self, other):
        return self.archive is other.archive and (not other.path or PurePosixPath(self.path).is_relative_to(other.path))
    def relative_to(self, other):
        if not self.is_relative_to(other):raise ValueError('Bronpad buiten de geselecteerde analysestand')
        return PurePosixPath(self.path).relative_to(other.path) if other.path else PurePosixPath(self.path)
    def is_file(self):return self.path in self.archive.files
    def original_identity(self):
        recipe=self.archive.files[self.path]
        self.archive.used[self.path]={'sha256':recipe['sha256'],'size':recipe['size'],'verification':'recorded-original-analysis-identity'}
        return recipe['sha256']
    def read_bytes(self):return self.archive.bytes(self.path)
    def read_text(self,encoding='utf-8'):return self.read_bytes().decode(encoding)
    @property
    def stem(self):return PurePosixPath(self.path).stem
