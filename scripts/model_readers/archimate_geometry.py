"""Original pure geometry renderer excerpt; no layout or semantics computed."""
import html,math,textwrap
NS='http://www.opengroup.org/xsd/archimate/3.0/'

N={'a':NS}

Q=lambda s:'{'+NS+'}'+s

TYPES={'BusinessActor':'Bedrijfsactor','BusinessRole':'Bedrijfsrol','BusinessProcess':'Bedrijfsproces','BusinessFunction':'Bedrijfsfunctie','BusinessService':'Bedrijfsservice','BusinessObject':'Bedrijfsobject','BusinessEvent':'Gebeurtenis','Capability':'Capability','Driver':'Drijfveer','Goal':'Doel','Requirement':'Eis','Constraint':'Beperking','Product':'Product','Contract':'Contract','Representation':'Representatie','Grouping':'Groepering','Outcome':'Effect'}

COLORS={'Capability':'#fae1bc','Driver':'#eae2f8','Goal':'#eae2f8','Requirement':'#eae2f8','Constraint':'#eae2f8','Outcome':'#eae2f8'}

DEFS='''<defs>
<marker id="open" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="11" refY="6" orient="auto-start-reverse"><path d="M1 1 L11 6 L1 11" fill="none" stroke="#425873" stroke-width="1.5"/></marker>
<marker id="tri" markerUnits="userSpaceOnUse" markerWidth="15" markerHeight="15" refX="14" refY="7.5" orient="auto-start-reverse"><path d="M1 1 L14 7.5 L1 14 Z" fill="white" stroke="#425873" stroke-width="1.5"/></marker>
<marker id="filled" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="11" refY="6" orient="auto-start-reverse"><path d="M1 1 L11 6 L1 11 Z" fill="#425873"/></marker>
<marker id="agg" markerUnits="userSpaceOnUse" markerWidth="19" markerHeight="13" refX="1" refY="6.5" orient="auto"><path d="M1 6.5 L9 1 L17 6.5 L9 12 Z" fill="white" stroke="#425873" stroke-width="1.5"/></marker>
<marker id="comp" markerUnits="userSpaceOnUse" markerWidth="19" markerHeight="13" refX="1" refY="6.5" orient="auto"><path d="M1 6.5 L9 1 L17 6.5 L9 12 Z" fill="#425873"/></marker>
<marker id="dot" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" refX="5" refY="5"><circle cx="5" cy="5" r="4" fill="#425873"/></marker></defs>'''

def attrs(r):
    t=r['model_type']; p=r.get('properties',{}); a=''
    if t in ('Realization','Specialization'): a=(' stroke-dasharray="8 5"' if t=='Realization' else '')+' marker-end="url(#tri)"'
    elif t=='Influence': a=' stroke-dasharray="3 5" marker-end="url(#open)"'
    elif t=='Assignment': a=' marker-start="url(#dot)" marker-end="url(#filled)"'
    elif t=='Serving': a=' marker-end="url(#open)"'
    elif t=='Triggering': a=' marker-end="url(#filled)"'
    elif t=='Flow': a=' stroke-dasharray="8 5" marker-end="url(#filled)"'
    elif t=='Aggregation': a=' marker-start="url(#agg)"'
    elif t=='Composition': a=' marker-start="url(#comp)"'
    elif t=='Access':
        mode=p.get('access_type',p.get('accessType','Access'))
        a=' stroke-dasharray="5 5"'+(' marker-start="url(#open)"' if mode in ('Read','ReadWrite') else '')+(' marker-end="url(#open)"' if mode in ('Write','ReadWrite') else '')
    elif t=='Association':
        if p.get('isDirected') is True or p.get('isDirected')=='true': a=' marker-end="url(#open)"'
    else: raise ValueError('Unsupported relationship: '+t)
    return a

def wrapped(s,n): return textwrap.wrap(s,n,break_long_words=False,break_on_hyphens=False) or ['']

def anchor(box,p):
    x,y,w,h=box; cx=x+w/2;cy=y+h/2;dx=p[0]-cx;dy=p[1]-cy
    k=min(w/2/abs(dx) if dx else 1e30,h/2/abs(dy) if dy else 1e30)
    return (cx+dx*k,cy+dy*k) if dx or dy else (cx,cy)

def old_geometry(xv):
    nodes={n.get('identifier'):tuple(float(n.get(k)) for k in ['x','y','w','h']) for n in xv.findall('a:node',N)}
    es=[]
    for c in xv.findall('a:connection',N):
        s,t=c.get('source'),c.get('target');p=[(float(b.get('x')),float(b.get('y'))) for b in c.findall('a:bendpoint',N)]
        center=lambda box:(box[0]+box[2]/2,box[1]+box[3]/2)
        es.append(dict(id=c.get('identifier'),source=s,target=t,points=[anchor(nodes[s],p[0] if p else center(nodes[t]))]+p+[anchor(nodes[t],p[-1] if p else center(nodes[s]))]))
    return nodes,es

def txt(x,y,s,size=14,anchor='start',color='#20344c'):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" text-anchor="{anchor}">{html.escape(s)}</text>'

def svg(name,purpose,nodes,texts,edges,labels,els,rels,xv,clusters=None):
    W=max(1000,max(x+w for x,y,w,h in nodes.values())+50,max((l['box'][0]+l['box'][2]+50 for l in labels),default=0)); H=max(max(y+h for x,y,w,h in nodes.values()),max((l['box'][1]+l['box'][3] for l in labels),default=0))+135
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}" height="{H:.2f}" viewBox="0 0 {W:.2f} {H:.2f}" role="img"><title>{html.escape(name)}</title><desc>{html.escape(purpose)} Afzonderlijke routes; kruisende lijnen vormen geen knooppunt.</desc>',DEFS,'<rect width="100%" height="100%" fill="#f7f9fc"/>']
    for i,line in enumerate(wrapped(name,max(30,int((W-80)/14)))):parts.append(txt(40,38+27*i,line,23))
    for i,line in enumerate(wrapped(purpose,max(50,int((W-80)/8)))):parts.append(txt(40,83+18*i,line,13))
    for cluster in clusters or []:
        x,y,w,h=cluster['box'];parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="8" fill="#eef2f8" stroke="#c5d0de"/>');parts.append(txt(x+16,y+24,cluster['name'],18))
    # White halos distinguish crossings, not concealed/shared paths. Routing audit is separate.
    for e in edges:
        ps=' '.join(f'{x:.2f},{y:.2f}' for x,y in e['points']); r=rels[e['relationship']]
        shape=f'<path d="{e["svg_path"]}"' if e.get('svg_path') else f'<polyline points="{ps}"'
        parts.append(f'<g data-connection="{html.escape(e["id"])}" data-relation-id="{html.escape(e["relationship"])}"><title>{html.escape(r.get("name",r["model_type"]))}</title>{shape} fill="none" stroke="#f7f9fc" stroke-width="5"/>{shape} fill="none" stroke="#425873" stroke-width="1.6"{attrs(r)}/></g>')
    edge_by_id={e['id']:e for e in edges}
    for l in labels:
        x,y,w,h=l['box'];parts.append(f'<g data-label="{html.escape(l["id"])}" data-connection="{html.escape(l["id"])}" data-relation-id="{html.escape(edge_by_id[l["id"]]["relationship"])}"><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="3" fill="#f7f9fc"/>')
        for (x,y),s,w in l['texts']:parts.append(txt(x,y,s,12,'middle'))
        parts.append('</g>')
    for n in xv.findall('a:node',N):
        id=n.get('identifier');e=els[n.get('elementRef')];x,y,w,h=nodes[id]
        parts.append(f'<g data-element="{html.escape(e["id"])}"><title>{html.escape(e["name"])} — {html.escape(e["model_type"])}</title><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="4" fill="{COLORS.get(e["model_type"],"#fff1c7")}" stroke="#667b93" stroke-width="1.3"/>')
        for i,((tx,ty),s,tw) in enumerate(texts[id]):parts.append(txt(tx,ty,s,12 if i==len(texts[id])-1 else 16,'middle'))
        parts.append('</g>')
    foot=['ArchiMate • Functionele namen; elementtypen staan onder de naam.','Pijlen en lijnsymbolen bepalen de relatie. Links/rechts of boven/onder betekent op zichzelf geen volgorde.','Kruisingen zijn geen knooppunten. Beoogde bijdragen zijn geen bewijs van feitelijk doelbereik.']
    for i,line in enumerate(foot):parts.append(txt(40,H-75+22*i,line,12))
    return ''.join(parts+['</svg>'])
