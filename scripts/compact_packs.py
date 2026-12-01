#!/usr/bin/env python3
"""Apply bounded lossless compression to shared JSON packages, keeping references stable."""
import argparse
import base64
import gzip
import json
from pathlib import Path
from migration_store import digest, encoded


def compact(root):
    before=after=changed=0
    paths=list((Path(root)/'pool/packs').rglob('*.json'))+list((Path(root)/'pool/index').rglob('*.json'))
    for path in sorted(paths):
        raw=path.read_bytes();before+=len(raw)
        value=json.loads(raw)
        if isinstance(value,dict) and value.get('encoding')=='gzip-base64-json-v1':
            after+=len(raw);continue
        sha=path.stem.split('-')[-1]
        if digest(raw)!=sha:raise ValueError('Poolpakket was al beschadigd')
        if len(raw)>64*1024*1024:raise ValueError('Poolpakket overschrijdt decompressiegrens')
        compressed=base64.b64encode(gzip.compress(raw,compresslevel=6,mtime=0)).decode('ascii')
        packed=encoded({'encoding':'gzip-base64-json-v1','sha256':sha,'size':len(raw),'payload':compressed})
        if len(packed)<len(raw):
            temp=path.with_suffix('.tmp');temp.write_bytes(packed);temp.replace(path);changed+=1;after+=len(packed)
        else:after+=len(raw)
    return {'packages_compacted':changed,'before_bytes':before,'after_bytes':after}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repository',type=Path);args=p.parse_args()
    print(json.dumps(compact(args.repository)))
