import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import json, math, struct, sys, hashlib,itertools as it
from pathlib import Path
from collections import defaultdict
file = Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else Path(bpy.data.filepath).with_suffix('.glb')
b=file.read_bytes()
sz=struct.unpack_from('<I',b,12)[0]
g=json.loads(b[20:20+sz])
def get(i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]
    assert 'byteStride' not in v
    fmt={5126:'f',5125:'I',5123:'H'}[a['componentType']]
    dims={'VEC3':3,'SCALAR':1}[a['type']]
    idx=28+sz+v.get('byteOffset',0)+a.get('byteOffset',0)
    return struct.unpack_from('<'+str(dims*a['count'])+fmt,b,idx)
def triple(t):return zip(*[iter(t)]*3)
verts=[];tri=[];owners=[];objects={}; groups={};bvh={};bounds={};different=[]
dep=bpy.context.evaluated_depsgraph_get()
def flat(v): return set(tuple(round(c,5) for c in pt) for pt in v)
def err(A,B):return max(min((Vector(a)-Vector(b)).length for b in B) for a in A)
for id in g['scenes'][g['scene']]['nodes']:
    n=g['nodes'][id];name=n['name']; t=n.get('translation',[0,0,0])
    assert not any(k in n for k in ('matrix','rotation','scale','children'))
    prim,=g['meshes'][n['mesh']]['primitives']
    # glTF to Blender z-up; Vector rounds to float32 as in the JS viewer
    xyz=[Vector((x+t[0],-z-t[2],y+t[1])) for x,y,z in triple(get(prim['attributes']['POSITION']))]
    tris=list(triple(get(prim['indices'])))
    o=bpy.data.objects[name].evaluated_get(dep)
    original=[o.matrix_world @ v.co for v in o.data.vertices]
    if flat(xyz)!=flat(original):
        maxerr=max(err(original,xyz),err(xyz,original))
        if maxerr>5e-6: different.append((name,maxerr))
    groups[name]=o.get('group')
    objects[name]=(xyz,tris,prim['material'])
    bounds[name]=[(min(row),max(row)) for row in zip(*xyz)]
    bvh[name]=BVHTree.FromPolygons(xyz,tris,all_triangles=True,epsilon=1e-6)
    tri.extend(tuple(k+len(verts) for k in f) for f in tris)
    verts.extend(xyz);owners.extend([name]*len(tris))
tree=BVHTree.FromPolygons(verts,tri,all_triangles=True)
print('exact',hashlib.sha256(b).hexdigest(),len(objects),'objects;',len(tri),'triangles', 'mismatch',different)
print('blend not exported',set(o.name for o in bpy.data.objects if o.type=='MESH') - objects.keys())
assert not different
def hit(tree,org,dir,maxd=500):
    pt,nrm,k,d=tree.ray_cast(org,dir,maxd)
    return None if pt is None else (owners[k],round(d,4))
def touch(a,b):
    if any(x>X+1e-6 or y>Y+1e-6 for (x,Y),(y,X) in zip(bounds[a],bounds[b])):return False
    return bool(bvh[a].overlap(bvh[b]))
graph={name:set() for name in objects}
for a,c in it.combinations(objects,2):
    if touch(a,c): graph[a].add(c);graph[c].add(a)
def connected(start,restrict=None):
    cc=set(); todo=[start]
    while todo:
        x=todo.pop()
        if x in cc or (restrict and x not in restrict):continue
        cc.add(x);todo.extend(graph[x]-cc)
    return cc
def components(domain):
    missing=set(domain);cc=[]
    while missing:
        found=connected(min(missing),domain);cc.append(sorted(found));missing-=found
    return sorted(cc,key=len,reverse=True)
gt={n for n in objects if groups[n]=='gate'}
gc=components(gt)
errors=[]
def require(ok,msg):
    if not ok: errors.append(msg)
require(set(o.name for o in bpy.data.objects if o.type=='MESH' and o.get('group')!='context') == objects.keys(),'export set')
require(len(gc)==1,'gate split')
cc=components(objects)
print('contact assemblies:',len(cc),'overall,',len(gc),'gate-only')
require(len(cc)==1,'detached geometry')
for rail in ['gate upper rail','gate continuous photographed bottom bar']:
    required={n for n in objects if n.startswith('painted street jamb') or ' stile ' in n}
    require(len(required)==8 and required <= graph[rail],rail+' supports')
for letter in 'AB':
    name='right gridded inset '+letter
    crossings={name+f' crossing {j}' for j in range(8)}
    for i in range(10):
        require(crossings<=graph[name+f' upright {i}'],name+' upright '+str(i))
for rail in [n for n in objects if n.startswith('front top rail')]:
    require(sum(s.startswith('roof rail end ') for s in graph[rail])==2,rail+' supports')
for i in range(1,5):
    p=f'baranda {i} '
    supports={n for n in objects if n.startswith(p+'rail support ')}
    rails={n for n in objects if n.startswith(p+'metal rail ')}
    require(len(supports)==2 and len(rails)==(1 if i<3 else 3) and all(supports<=graph[n] for n in rails),p+'supports')
    parts={n for n in objects if n.startswith(p)}
    require(parts<=connected(p+'slab',parts),p+'attachment')
    assert not (connected(p+'slab',parts-supports) & rails)
    x=5.48; h=[2.94,5.73,8.47,11.19][i-1]+1.64
    front=hit(tree,(x,-1,h),(0,1,0),2.3)
    require(front and front[0].startswith(p+'recessed door') and front[1]>1.95,p+'lost recess')
# Test a displaced rail against its actual supports, not the authoring bounds.
name='baranda 1 metal rail 0'
xyz,faces,_=objects[name]
shifted=BVHTree.FromPolygons([v+Vector((0,0,.08)) for v in xyz],faces,all_triangles=True)
supports=[bvh[n] for n in objects if n.startswith('baranda 1 rail support')]
assert len(supports)==2 and all(not shifted.overlap(post) for post in supports)
# Compare same-facing flat extents; this does not claim depth stability on every GPU.
planes=defaultdict(list)
for name,(xyz,faces,material) in objects.items():
    for axis,extremes in enumerate(bounds[name]):
        for sign,v in enumerate(extremes):
            flats=[q for q in xyz if abs(q[axis]-v)<.000002]
            if len(flats)<3: continue
            uv=[(min(q),max(q)) for j,q in enumerate(zip(*flats)) if j!=axis]
            planes[axis,sign,round(v,5)].append((name,uv))
def overlaps(candidates):
    return [(a,c) for (a,p),(c,q) in it.combinations(candidates,2)
            if all(min(x,y)-max(u,v)>.00001 for (u,x),(v,y) in zip(p,q))]
duplicates=[pair for c in planes.values() for pair in overlaps(c)]
print('coincident same-facing panel extents:',len(duplicates))
require(not duplicates,'panel depth ties')
test=next(x for v in planes.values() for x in v if x[0]=='floor 1 side right')
assert overlaps([test,test])
# Near shell only: a rear wall must not make a gap at the street pass.
levels=[2.94,5.73,8.47,11.19,14.03]
count=misses=0
for i,(base,top) in enumerate(zip(levels,levels[1:]),1):
    for side,src,direction,stop in [('front',lambda x,h:(x,-1,h),(0,1,0),12180),
        ('right',lambda y,h:(13,y,h),(-1,0,0),17175),('left',lambda y,h:(-1,y,h),(1,0,0),17175),
        ('back',lambda x,h:(x,18,h),(0,-1,0),12180)]:
        lost=0
        for j in range(70,stop,10):
            x=(j+.33)*.001
            for h in range(50,int((top-base)*1000-144),10):
                point=src(x,base+(h+.51)*.001)
                if tree.ray_cast(point,direction,2.3)[0] is None: lost+=1
                count+=1
        misses+=lost
        require(not lost,f'floor {i} {side}: {lost} gap rays')
print('upper shell ray misses',misses,'of',count)
# Plant the old opening by removing just the top side, leaving the rest in place.
probe=(13,.64,12.72);toward=(-1,0,0)
require(hit(tree,probe,toward,2.3) is not None,'right wall witness')
broken=BVHTree.FromPolygons(verts,[t for n,t in zip(owners,tri) if n!='floor 4 side right'],all_triangles=True)
assert broken.ray_cast(probe,toward,2.3)[0] is None
print('controls: displaced rail, duplicate plane, missing right wall and four support disconnections detected')
if errors: raise ValueError('; '.join(errors))
