"""Read an explicitly selected flow report; preserve claims, never infer legal edges."""
import hashlib, html, json, re, textwrap, importlib.util
from pathlib import Path

# Single versioned contract shared with the report producer; fail closed if absent.
# Vendored shared contract, unchanged; this compatibility package reads archive JSON.
from . import flow_report_contract as contract
ID, HEADERS, tables = contract.ID, contract.HEADERS, contract.tables

def plain_links(text):
    return re.sub(r'\[\[([^\]]+)\]\]',lambda m:m[1].replace('\\|','|').split('|')[-1],text)

def note_targets(text):
    return {match.replace('\\|', '|').split('|', 1)[0]
            for match in re.findall(r'\[\[([^\]]+)\]\]', text)}


def local_passage(content, anchor):
    headings = list(re.finditer(r'^(#+) (.+)$', content, re.M))
    matches = [i for i, heading in enumerate(headings) if heading[2] == anchor]
    if len(matches) != 1:
        return None
    index = matches[0]
    start = headings[index]
    end = next((heading.start() for heading in headings[index + 1:]
                if len(heading[1]) <= len(start[1])), len(content))
    return content[start.end():end].strip()

from .archive import source_identity as digest, source_size, source_identity_at
def safe_path(v, name):
    p=(v/name).resolve()
    if not p.is_relative_to(v.resolve()): raise ValueError('Gegevensstromen: pad buiten vault')
    if not p.is_file(): raise ValueError('Gegevensstromen: ontbrekend bestand '+str(name))
    return p

def svg_sheet(flows, title, number):
    return ''  # JSON-only presentation projection; no generated SVG artifact.


def load(v, analysis, config, media):
    if config.get('schema_version')!=contract.CONFIG_VERSION: raise ValueError('Onbekend gegevensstromen-invoercontract')
    if config.get('format') in contract.JSON_FORMATS:
        import importlib.util
        from importlib import import_module
        native=import_module('.'+{'field-proof-json-v1':'data_flows_fieldproof','register-json-v1':'data_flows_register','scope-json-v1':'data_flows_scope','native-json-v1':'data_flows_native'}[config['format']], __package__)
        return native.load(v,analysis,config,media,globals())
    if config.get('format') not in (None,contract.VERSION):raise ValueError('Onbekend gegevensstromenrapportformaat')
    p=safe_path(v,config['report']); raw=p.read_bytes(); text=raw.decode('utf-8'); inputs={str(p.relative_to(v)):digest(raw)}
    groups={k:{} for k in HEADERS.values()}; sources=[]; sections={}; current=None
    for line in text.splitlines():
        if line.startswith('## '):current=line[3:].strip();sections[current]=[]
        elif current:sections[current].append(line)
    for section,headers,rows in contract.checked_tables(text):
        category=HEADERS.get(headers[0])
        if category:
            seen=set()
            for row in rows:
                rid=row[headers[0]]
                if not ID.fullmatch(rid) or rid.split('-')[0]!=headers[0].split('-')[0] or rid in seen: raise ValueError('Dubbele/ongeldige gegevensstroom-id: '+rid)
                seen.add(rid);record=groups[category].setdefault(rid,{'id':rid,'fields':{},'category':category})
                for key,value in row.items():
                    if key==headers[0]:continue
                    if key in record['fields'] and record['fields'][key]!=value:raise ValueError('Conflicterende tabelwaarden: '+rid+' '+key)
                    record['fields'][key]=value
                if category=='relations':record['model_category']=section
        elif headers[0]=='Bron-id':
            for row in rows:
                links=re.findall(r'\[\[([^\]]+)\]\]',row.get('Titel en vindplaats',''))
                if links:
                    # Display aliases are labels, never part of a filesystem path.
                    target=links[0].replace('\\|','|').split('|',1)[0]
                    label=plain_links('[['+links[0]+']]')
                    sources.append({'code':row['Bron-id'],'name':label,'link':target,'description':row.get('Identificatie / versie','')})
    contract.validate_groups(groups)
    all_ids=set().union(*(set(d) for d in groups.values()))
    for group in groups.values():
        for record in group.values():
            fields=record['fields'];record['name']=plain_links(fields.get('Naam') or fields.get('Handeling') or (fields.get('Categorie') if record['category']=='issues' else None) or fields.get('Vraag of conflict') or fields.get('Semantische relatie') or record['id'])
            refs=set(ID.findall(' '.join(fields.values())))
            if refs-all_ids:raise ValueError('Onbekende rapportreferenties: '+str(refs-all_ids))
            record['issue_ids']=sorted(r for r in refs if r in groups['issues'])
    for f in groups['flows'].values():
        fields=f['fields']
        for required in contract.FLOW_FIELDS:
            if required not in fields:raise ValueError('Stroomveld ontbreekt: '+f['id']+' '+required)
        f.update(source=plain_links(fields['Bron / beschikbaarsteller']),target=plain_links(fields['Bestemming / raadpleger']),species_ids=ID.findall(fields['GS-ids']))
        if not f['species_ids'] or any(x not in groups['species'] for x in f['species_ids']):raise ValueError('Stroom zonder geldige gegevensinhoud')
    entities={e['id']:e for e in analysis['elements']}
    for r in groups['relations'].values():
        fields=r['fields'];r['analysis_id']=fields['Analyse-id'];r['status']=fields['Matchstatus'];r['target_id']=None
        if r['analysis_id'] not in all_ids:raise ValueError('Relatie zonder analyse-element')
        if r['status'] not in ['gekoppeld','ambigu','ontbreekt','nog niet gecontroleerd']:raise ValueError('Onbekende matchstatus')
        if r['status']=='gekoppeld':
            target=fields['Doelmodel-id en gecontroleerde vindplaats'].split(' — ')[0]
            if target not in entities:raise ValueError('Modelmatch ontbreekt: '+target)
            r['target_id']=target
            links=re.findall(r'\[\[([^\]]+)\]\]',fields['Doelmodel-id en gecontroleerde vindplaats'])
            link_target=links[0].replace('\\|','|').split('|',1)[0] if len(links)==1 else ''
            # Scope headings may refine a match, but cannot substitute another note.
            # The exact heading is validated below for every explicit link.
            link_target=link_target.partition('#')[0]
            if not link_target or link_target.removesuffix('.md')+'.md'!=entities[target].get('note_path'):raise ValueError('Modelmatch heeft verkeerd pad: '+target)
    # Validate every explicit note/heading target, also evidence outside the canonical source selection.
    validated_links=set()
    for target in note_targets(text):
        validated_links.add(target);base,_,anchor=target.partition('#');q=safe_path(v,base if base.endswith('.md') else base+'.md');b=q.read_bytes();inputs[str(q.relative_to(v))]=digest(b)
        if anchor and not any(x.lstrip('#').strip()==anchor for x in b.decode('utf-8').splitlines() if x.startswith('#')):raise ValueError('Bronheading ontbreekt: '+target)
    # Keep full local source passages in an explicitly separate supplement, not new legal elements.
    for src in sources:
        base,_,anchor=src['link'].partition('#');q=safe_path(v,base+'.md');content=q.read_text()
        passages=[]
        if anchor:
            m=re.search(r'^## '+re.escape(anchor)+r'\s*\n(.*?)(?=^## |\Z)',content,re.M|re.S)
            passages=[{'title':anchor,'text':m[1].strip(),'note_path':str(q.relative_to(v))+'#'+anchor}] if m else []
        else:
            for m in re.finditer(r'^## Artikel ([^\n]+)\n(.*?)(?=^## |\Z)',content,re.M|re.S):
                passages.append({'title':'Artikel '+m[1],'article':m[1],'text':m[2].strip(),'note_path':str(q.relative_to(v))+'#Artikel '+m[1]})
        src['passages']=passages
    # Explicit source-note identity outranks display aliases or shorthand citations.
    source_notes={}
    for src in analysis.get('sources',[]):
        if src.get('note_path'):source_notes.setdefault(src['note_path'].removesuffix('.md'),[]).append(src)
    document_paths={src['link'].split('#')[0] for src in sources if src.get('passages')}
    # Reports also cite archived supplementary passages directly in flow grounds.
    grounding_targets = {target for flow in groups['flows'].values()
                         for target in note_targets(flow['fields'].get('Grondslag', ''))}
    source_targets={}
    for target in sorted(validated_links):
        base,_,anchor=target.partition('#');base=base.removesuffix('.md')
        matches=source_notes.get(base,[])
        group=False
        if len(matches)>1:
            # A source note is a container, not a synthetic evidence record.
            # Preserve the legacy unique article/paragraph resolution only when
            # all records have the same complete legal identity.
            identities={(s.get('law_id'),s.get('article')) for s in matches}
            ids=[s.get('id') for s in matches]
            if any(not x for identity in identities for x in identity) or any(not x for x in ids) or len(ids)!=len(set(ids)):
                raise ValueError('Onvolledige/dubbele canonieke bronidentiteit: '+base)
            if any(sum(s.get('id')==sid for s in analysis.get('sources',[]))!=1 for sid in ids):
                raise ValueError('Dubbele canonieke bronidentiteit: '+base)
            if anchor and sum(line.lstrip('#').strip()==anchor for line in safe_path(v,base+'.md').read_text().splitlines() if line.startswith('#'))!=1:
                raise ValueError('Ambigue canonieke bronheading: '+target)
            paragraph=re.fullmatch(r'Lid (.+)',anchor)
            narrowed=([s for s in matches if s.get('paragraph')==paragraph[1] and not s.get('item')] if paragraph else
                      [s for s in matches if not s.get('paragraph') and not s.get('item')] if not anchor else [])
            if len(identities)==1 and len(narrowed)==1:
                matches=narrowed
            elif anchor:
                raise ValueError('Ambigue canonieke bronnotitie: '+target)
            else:
                group=True
        if matches:
            src=matches[0];note=safe_path(v,base+'.md').read_text();m=re.search(r'^name: (.+)$',note,re.M);heading=re.search(r'^# (.+)$',note,re.M)
            label=m[1].strip('"\'') if m else heading[1] if heading else src.get('locator',src['id'])
            if anchor and src.get('paragraph'):label+=' — '+anchor
            source_targets[target]=({'kind':'canonical_group','source_ids':[s['id'] for s in matches],'label':label,'note_path':src['note_path']}
                                    if group else {'kind':'canonical','source_id':src['id'],'label':label,'note_path':src['note_path']})
        elif anchor and (base in document_paths or target in grounding_targets):
            excerpt = local_passage(safe_path(v,base+'.md').read_text(), anchor)
            if not excerpt:
                continue
            label=Path(base).name+' — '+anchor
            source_targets[target]={'kind':'local','label':label,'note_path':target,'excerpt':excerpt,'scope_note':'Aanvullende bewaarde passage waarnaar het rapport verwijst. Bronversie volgens het rapport; gelding op de peildatum is niet onafhankelijk bevestigd.'}
    routes=[];covered=set(); route_ids=set()
    for route in config.get('routes',[]):
        if not route.get('name') or not re.fullmatch(r'[a-z0-9-]+',route['id']) or route['id'] in route_ids:raise ValueError('Ongeldige/dubbele leesroute')
        route_ids.add(route['id']);ids=route['flow_ids']
        if not ids or len(ids)!=len(set(ids)) or set(ids)-set(groups['flows']):raise ValueError('Leesroute bevat ontbrekende/dubbele stroom')
        covered.update(ids);sheets=[]
        for i in range(0,len(ids),6):
            selected=[groups['flows'][fid] for fid in ids[i:i+6]];markup=svg_sheet(selected,route['name'],route['id']+'-'+str(i//6));name='gegevensstromen-'+digest(markup.encode())[:24]+'.svg';media[name]=markup.encode()
            sheets.append({'markup':markup,'path':'media/'+name,'flow_ids':ids[i:i+6]})
        routes.append({'id':route['id'],'name':route['name'],'flow_ids':ids,'sheets':sheets})
    if covered!=set(groups['flows']):raise ValueError('Niet alle stromen hebben een zichtbare leesroute')
    def fm(key):
        m=re.search(r'^'+key+r':\s*["\']?([^\n"\']+)',text,re.M);return m[1].strip() if m else None
    result={'schema_version':'1.0','report_path':str(p.relative_to(v)),'report_name':p.stem,'report_id':fm('id'),'reference_date':fm('reference_date'),'test_date':fm('test_date'),'routes':routes,'sources':sources,
            'validated_links':sorted(validated_links),'source_targets':source_targets,
            'scope_text':'\n'.join(sections.get('Scope en bronnen',[])).split('### Bronnenregister')[0].strip(),
            'evidence_text':'\n'.join(sections.get('Scope en bronnen',[])).partition('### Bewijsconventies')[2].strip(),
            'counts':{k:len(d) for k,d in groups.items()},**{k:list(d.values()) for k,d in groups.items()}}
    result['overall']=overall_diagram(result,entities,media)
    return result,inputs

def overall_diagram(data, entities, media):
    return None  # Browser renders explicit JSON flow endpoints, not native assets.
