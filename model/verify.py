import json, math, struct
from pathlib import Path

base=Path(__file__).parent
p=json.loads((base/'parts.json').read_text())
assert all(len(v)==7 and all(math.isfinite(n) for n in v[:6]) and all(v[i]<v[i+1] for i in (0,2,4)) for v in p.values())
assert len([n for n in p if n.startswith('baranda ') and n.endswith(' slab')])==4
assert any(n.startswith('right gridded inset A') for n in p) and any(n.startswith('right gridded inset B') for n in p)
def blocked(a,b,c,d,e,f,skip=()):
 return [k for k,(x,X,y,Y,z,Z,g) in p.items() if g not in skip and x<b and X>a and y<d and Y>c and z<f and Z>e]
for x in (9.80,11.12):
 assert not any('slat' in k for k in blocked(x-.03,x+.03,-.12,-.02,.68,.80))
# The prominent upright divides the insets; the slats in each cutout stay clear.
assert all(v[6]=='gate' for k,v in p.items() if k.startswith('right gridded inset'))
assert any('stile' in k for k in blocked(10.47,10.53,-.15,.02,.34,1.50))
assert not any('slat' in k for k in blocked(9.55,10.30,-.13,-.02,.35,1.49))
assert not any('slat' in k for k in blocked(10.68,11.64,-.13,-.02,.35,1.49))
assert len([k for k in p if k.startswith('gate panel 1 slat')])>=10
# Independent supports: bounding volumes must overlap, not float.
def joined(a,b):
 return all(min(a[i+1],b[i+1])>max(a[i],b[i]) for i in (0,2,4))
def closes_corner(front,side):
 return joined(front,side) and side[3] > 1.04
for floor in (3,4):
 front,side=(p[f'floor {floor} {part}'] for part in ('final bay','side right'))
 assert closes_corner(front,side)
 old=side.copy();old[2]=1.04
 assert not closes_corner(front,old)
stiles=[v for k,v in p.items() if ' stile ' in k]
jambs=[p[f'painted street jamb {i}'] for i in (0,1)]
def anchored(rail,posts):
 return len(posts)==6 and all(joined(rail,v) for v in posts+jambs)
upper=p['gate upper rail']
assert anchored(upper,stiles) and anchored(p['gate continuous photographed bottom bar'],stiles)
short=[v.copy() for v in stiles]
for v in short:v[5]=2.35
assert not anchored(upper,short)
old=upper.copy();old[0]=.30
assert not anchored(old,stiles)
for floor in range(1,5):
 name=f'baranda {floor} '
 assert joined(p[name+'slab'],p[name+'front parapet'])
 assert joined(p[name+'front parapet'],p[name+'thin coping'])
for prefix in ('right gridded inset A','right gridded inset B'):
 uprights=[v for k,v in p.items() if k.startswith(prefix+' upright')]
 crossings=[v for k,v in p.items() if k.startswith(prefix+' crossing')]
 assert len(uprights)==10 and all(any(joined(u,c) for c in crossings) for u in uprights)
for key,v in p.items():
 if 'external grille' in key:
  prefix=key.split(' external grille')[0]
  assert any(joined(v,m) for k,m in p.items() if k.startswith(prefix+' mullion'))
lift=list(p['baranda 2 front parapet']);lift[4]+=.04
assert not joined(p['baranda 2 slab'],lift)
# An open vehicle approach must not be modeled as a solid wall. Gate is intentionally closed in the historical study.
assert any('gate panel' in k for k in blocked(5.25,7.40,-.15,.20,.35,1.80))
assert not blocked(5.25,7.40,-.15,3.10,.35,1.80,('gate',))
# Mutating documented lanes must cause the same geometric predicate to reject.
p['planted false wall']=(5.4,5.6,.2,.4,.3,2,'fabric')
assert blocked(5.25,7.40,-.15,3.10,.35,1.80,('gate',))==['planted false wall']
b=(base/'uttara-walkup.glb').read_bytes()
m,v,n=struct.unpack_from('<4sII',b)
assert (m,v,n)==(b'glTF',2,len(b))
l,k=struct.unpack_from('<I4s',b,12)
assert k==b'JSON'
g=json.loads(b[20:20+l])
assert len(g['meshes'])>100 and len(g['materials'])>=6
active={g['nodes'][i]['name']:g['nodes'][i] for i in g['scenes'][g['scene']]['nodes']}
for name,part in p.items():
 if not (name.startswith(('painted street jamb','photographed gate panel','right gridded inset','floor 3 side right','floor 4 side right')) or name in ('gate upper rail','gate continuous photographed bottom bar')):
  continue
 node=active[name]
 assert not any(key in node for key in ('matrix','rotation','scale','children'))
 a,b,c,d,e,f,_=part
 expected=(a,e,-d,b,f,-c)
 x,y,z=node.get('translation',(0,0,0))
 mesh=g['meshes'][node['mesh']]['primitives']
 assert len(mesh)==1 and mesh[0].get('mode',4)==4
 access=g['accessors'][mesh[0]['attributes']['POSITION']]
 assert access['count']>=3
 actual=tuple(v+t for bound in ('min','max') for v,t in zip(access[bound],(x,y,z)))
 assert all(abs(v-w)<.0001 for v,w in zip(actual,expected)),name
print(f'{len(p)-1} parts, {len(g["meshes"])} GLB meshes; bounds, 4 barandas, 2 upper corners, both gate rails and grilles, open/closed approach and planted wall, slots and rail failures passed; rendered gate and corner bounds verified')
