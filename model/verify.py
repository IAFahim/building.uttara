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
print(f'{len(p)-1} parts, {len(g["meshes"])} GLB meshes; bounds, 4 barandas, both gate grilles, open/closed approach and planted wall passed')
