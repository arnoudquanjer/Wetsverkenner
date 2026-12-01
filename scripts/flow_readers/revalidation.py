"""Explicit, separately sealed dependency revalidation; never rewrite a report hash."""
import hashlib
import base64
import gzip
import json
from migration_store import safe
from .archive import source_identity

PROFILE = 'explicit-report-dependency-revalidation-v1'


def semantic_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def dependency_ids(report):
    return ({r['target_id'] for r in report['relations'] if r['match_status']=='gekoppeld'}
            | {r['norm_id'] for r in report['norm_coverage']}
            | {r['process_id'] for r in report['process_coverage']})


def verify_dependencies(report, current, previous, certificate):
    deps=certificate['dependencies'];ids=dependency_ids(report)
    if set(deps['elements']) != ids:
        raise ValueError('Herbinding dekt niet exact alle registerafhankelijkheden')
    for analysis in (current,previous):
        if analysis['analysis_id'] != certificate['analysis_id'] or analysis['scope']['reference_date'] != certificate['reference_date']:
            raise ValueError('Herbinding heeft een andere analyse of peildatum')
        if semantic_hash(analysis['scope']) != deps['scope_sha256'] or semantic_hash(analysis['sources']) != deps['sources_sha256']:
            raise ValueError('Scope of bronbewijs gewijzigd sinds herbindingscontrole')
        elements={r['id']:r for r in analysis['elements']}
        if len(elements)!=len(analysis['elements']):raise ValueError('Dubbele analyse-identiteit')
        for rid,sha in deps['elements'].items():
            if rid not in elements or semantic_hash(elements[rid]) != sha:
                raise ValueError('Registerafhankelijkheid gewijzigd: '+rid)


def prepare(archive, root, entry, manifest):
    """Only a hash-pinned publication outside immutable analysis bundles may opt in."""
    ref=entry.get('dependency_revalidation')
    if not ref:return None
    raw=safe(root,ref['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('Herbindingsbewijs gewijzigd')
    cert=json.loads(raw)
    if (cert.get('profile')!=PROFILE or cert.get('schema_version')!='1.0'
        or cert['analysis_id']!=manifest['analysis_id'] or cert['stand_id']!=manifest['stand_id']
        or cert['reference_date']!=manifest['reference_date']
        or cert['target_analysis_sha256']!=manifest['origin']['analysis_sha256']):
        raise ValueError('Herbindingsbewijs hoort bij een andere analysestand')
    config=entry['config'];report_raw=archive.bytes(config['report']);report=json.loads(report_raw)
    if source_identity(report_raw)!=cert['report_sha256'] or report['scope']['analysis_sha256']!=cert['original_report_analysis_sha256']:
        raise ValueError('Herbindingsbewijs hoort bij een ander oorspronkelijk register')
    snapshot=cert['comparison_snapshot'];projection=snapshot['dependency_projection']
    raw=safe(root,projection['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=projection['sha256']:raise ValueError('Vergelijkingsprojectie gewijzigd')
    envelope=json.loads(raw)
    if envelope.get('encoding')!='gzip-base64-json-v1':raise ValueError('Onbekende vergelijkingsprojectie')
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(envelope['data'],validate=True))) as stream:
        decoded=stream.read(16*1024*1024+1)
    if len(decoded)>16*1024*1024 or hashlib.sha256(decoded).hexdigest()!=projection['decoded_sha256']:
        raise ValueError('Inhoud vergelijkingsprojectie gewijzigd of te groot')
    previous=json.loads(decoded)
    current=json.loads(archive.bytes(manifest['origin']['analysis_path']))
    verify_dependencies(report,current,previous,cert)
    archive.validated_binding=cert
    return cert


def accepts(root,scope,raw,actual_hash):
    cert=getattr(getattr(root,'archive',None),'validated_binding',None)
    return bool(cert and cert['profile']==PROFILE
        and cert['target_analysis_sha256']==actual_hash
        and cert['original_report_analysis_sha256']==scope.get('analysis_sha256')
        and cert['report_sha256']==source_identity(raw))
