"""ArchiMate rectangle-with-type-icon notation, using registered model types only.

Presentation overlay: leaves original node bounds, labels, IDs and connections intact.
Symbols checked against Archi 5.11 (ArchiMate 3.2); no type inference from names.
"""
def node(tag,attrs=None,children=None,text=''):
 return [tag,{k:str(v) for k,v in (attrs or {}).items()},text,children or [],'',None]
def icon(kind):
 def path(d):return node('path',{'d':d})
 def rect(x,y,w,h,**extra):return node('rect',dict(x=x,y=y,width=w,height=h,**extra))
 def circle(x,y,r):return node('circle',dict(cx=x,cy=y,r=r))
 symbols={
 'BusinessActor':[circle(12,4,3),path('M12 7V16M5 10H19M12 16L6 23M12 16L18 23')],
 'BusinessRole':[node('ellipse',dict(cx=12,cy=5,rx=9,ry=3)),path('M3 5V19C3 23 21 23 21 19V5M3 19C3 15 21 15 21 19')],
 'BusinessProcess':[path('M2 7H14V2L23 12L14 22V17H2Z')],
 'BusinessService':[rect(2,7,21,11,rx=6)],
 'BusinessEvent':[path('M2 5H17L23 12L17 19H2L7 12Z')],
 'BusinessObject':[rect(3,3,18,19),path('M3 9H21')],
 'DataObject':[rect(3,3,18,19),path('M3 9H21M3 18H21')],
 'Contract':[rect(3,3,18,19),path('M3 9H21M7 13H17M7 17H17')],
 'Product':[rect(2,3,21,19),path('M2 8H12V3')],
 'Representation':[path('M3 3H21V19Q16 15 12 19Q7 23 3 19Z')],
 'Capability':[rect(2,17,5,5),rect(9,17,5,5),rect(16,17,5,5),rect(9,10,5,5),rect(16,10,5,5),rect(16,3,5,5)],
 'Requirement':[path('M7 4H23L16 21H0Z')],
 'Constraint':[path('M11 4H23L16 21H4ZM6 4L-1 21')],
 'Principle':[rect(5,2,14,21,rx=2),path('M12 5V15'),circle(12,19,0.8)],
 'Goal':[circle(12,12,10),circle(12,12,6),circle(12,12,2)],
 'Outcome':[circle(11,13,9),circle(11,13,5),path('M11 13L23 1M16 1H23V8')],
 'Driver':[circle(12,12,10),path('M12 2V22M2 12H22')],
 'Stakeholder':[circle(12,5,3),path('M12 8V16M6 11H18M12 16L6 23M12 16L18 23'),circle(12,12,11)],
 'Meaning':[path('M5 9C-2 4 8 -2 12 4C18 -2 27 5 21 10C29 17 20 26 14 21C7 29 -2 20 4 15C0 13 1 10 5 9Z')],
 'ApplicationComponent':[rect(5,3,18,19),rect(1,7,8,4),rect(1,15,8,4)],
 'Node':[path('M2 7L8 2H23V18L17 23H2ZM2 7H17V23M17 7L23 2')],
 'Device':[rect(2,2,21,15),path('M12 17V22M6 22H18')],
 'Artifact':[path('M4 2H16L22 8V23H4ZM16 2V8H22')],
 'BusinessFunction':[path('M2 2H22V22L12 16L2 22Z')],
 'BusinessCollaboration':[circle(9,12,8),circle(16,12,8)],
 'ApplicationService':[rect(2,7,21,11,rx=6)],
 'ApplicationProcess':[path('M2 7H14V2L23 12L14 22V17H2Z')],
 'TechnologyService':[rect(2,7,21,11,rx=6)],
 'Grouping':[rect(1,3,22,19,**{'stroke-dasharray':'4 2'}),path('M1 8H12V3')],
 }
 return symbols.get(kind)
def decorate(tree,model,registered_nodes=None):
 if model['notation']!='ArchiMate':return 0
 types={e['id']:e.get('model_type') for e in model['elements']};types.update(model.get('element_type_aliases',{}));count=0
 def walk(n):
  nonlocal count
  for c in list(n[3]):walk(c)
  target=n[5]
  kind=(registered_nodes or {}).get(id(n))
  if not kind and target and target[0] in ('elements','canonical'):kind=types.get(target[1])
  glyph=icon(kind)
  if not glyph:return
  box=next((c for c in n[3] if c[0]=='rect' and all(k in c[1] for k in ('x','y','width','height'))),None)
  if box is None:return
  a=box[1];x,y,w,h=(float(a[k]) for k in ('x','y','width','height'))
  if w<55 or h<35:return
  # Standard alternative notation: a rectangle carrying its element-type icon.
  size=min(28,h*.28);scale=size/24
  n[3].append(node('g',{'transform':f'translate({x+w-size-8:g} {y+7:g}) scale({scale:g})','fill':'none','stroke':'#30435b','stroke-width':1.5,'stroke-linecap':'round','stroke-linejoin':'round'},[node('title',text='ArchiMate · '+kind)]+glyph))
  count+=1
 walk(tree);return count
