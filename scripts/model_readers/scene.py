"""Convert original vector geometry to inert JSON primitives and exact targets."""
import re
import xml.etree.ElementTree as ET
from . import svg_identity as original

TAGS=original.ALLOWED
ATTRS=set(('id x y x1 y1 x2 y2 cx cy r rx ry width height d points viewBox preserveAspectRatio transform fill fill-rule clip-rule stroke stroke-width stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit opacity fill-opacity stroke-opacity font-size font-family font-weight font-style text-anchor dominant-baseline alignment-baseline dx dy rotate textLength lengthAdjust marker-start marker-mid marker-end markerWidth markerHeight markerUnits refX refY orient clip-path clipPathUnits mask maskUnits maskContentUnits gradientUnits gradientTransform xlink:href href offset stop-color stop-opacity patternUnits patternContentUnits patternTransform vector-effect visibility display').split())

def convert(raw,model,view,connections=None,published_targets=None):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('DTD/entities niet toegestaan in modelpreview')
    root=ET.fromstring(raw)
    if root.tag!='{'+original.NS+'}svg':raise ValueError('Modelpreview is geen SVG')
    original.flatten_text_rules(root)
    elements={e['id']:e for e in model['elements']};relations={r['id']:r for r in model['relations']}
    ids=set(view['element_refs']);rids=set(view['relation_refs'])
    if not ids<=elements.keys() or not rids<=relations.keys():raise ValueError('View heeft onbekende modelrecords')
    for rid in rids:
        if relations[rid]['source_id'] not in elements or relations[rid]['target_id'] not in elements:raise ValueError('Onbekend modeleindpunt')
    mid=model['model_id'];prefix='@'+mid+':'
    native_view={'id':mid+':'+view['id'],'notation':model['notation'],'entity_refs':list(ids),'relation_refs':[prefix+i for i in rids],
                 'bpmn_model_id':mid,'bpmn_connections':connections or {},'connection_refs':connections or {}}
    analysis={'elements':[{'id':i,'model_refs':[{'model':mid,'element':i}]} for i in ids],
              'relations':[{'id':prefix+i,'source_id':relations[i]['source_id'],'target_id':relations[i]['target_id'],'layer':'architectuur','model_refs':[{'model':mid,'relation':i}]} for i in rids]}
    relation_targets,report=original.relation_targets(root,analysis,native_view)
    node_count=0;edge_count=0;notation_nodes={}
    def primitive(n):
        nonlocal node_count,edge_count
        tag=original.local(n.tag)
        if tag not in TAGS:return None
        marker=(n.get('data-bpmn-id') if model['notation']=='BPMN' else None) or n.get('data-element') or n.get('data-element-id') or n.get('data-entity') or n.get('data-model-element-id') or n.get('data-bpmn-id')
        target=None
        own_model=n.get('data-model-id')
        if not own_model or own_model==mid:
            if published_targets is not None:
                if marker in published_targets:target=['canonical',published_targets[marker]]
            elif marker in ids and (tag in original.SHAPES or any(original.local(c.tag) in original.SHAPES for c in n.iter() if c is not n)):
                target=['elements',marker]
        if id(n) in relation_targets:
            rid,kind=relation_targets[id(n)];rid=rid[len(prefix):] if rid.startswith(prefix) else rid
            if rid in rids and published_targets is None:target=['relations',rid]
        if target:
            if target[0]=='relations':edge_count+=1
            else:node_count+=1
        attrs={}
        properties=list(n.attrib.items())+list(original.presentation_declarations(n.get('style','')))
        for k,v in properties:
            k='href' if original.local(k)=='href' else k
            if k not in ATTRS or original.unsafe_paint(v) or re.search(r'expression\s*\(',v,re.I):continue
            if k=='href' and not re.fullmatch(r'#[^\s]+',v):continue
            attrs[k]=v
        children=[p for c in n if (p:=primitive(c)) is not None]
        result=[tag,attrs,n.text or '',children,n.tail or '',target]
        if marker in ids:notation_nodes[id(result)]=elements[marker].get('model_type')
        return result
    tree=primitive(root)
    from .archimate_notation import decorate
    notation_icons=decorate(tree,model,notation_nodes)
    box=root.get('viewBox','').replace(',',' ').split()
    if len(box)!=4:
        def number(x):
            m=re.fullmatch(r'([0-9.]+)(?:px)?',x or '')
            if not m:raise ValueError('Modelpreview mist vaste afmetingen')
            return float(m[1])
        box=[0,0,number(root.get('width')),number(root.get('height'))]
    box=list(map(float,box))
    import math
    if not all(math.isfinite(x) for x in box) or box[2]<=0 or box[3]<=0:raise ValueError('Ongeldige viewBox')
    tree[1]['viewBox']=' '.join(str(x) for x in box)
    return {'schema_version':'1.0','profile':'inert-svg-primitives-v1','tree':tree,'view_box':box,
            'notation_icons':notation_icons,'linked_shapes':node_count,'linked_connections':edge_count,'relation_identity_report':report}
