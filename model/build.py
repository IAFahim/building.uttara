import bpy
from mathutils import Vector
from pathlib import Path
import sys,struct

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
def mat(name,rgb,metal=0,rough=.65):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return m
plaster=mat('01 painted mineral plaster',(.57,.58,.51))
blue=mat('01 faded blue paint',(.15,.32,.40))
rust=mat('02 terracotta masonry',(.47,.20,.13))
darkbrick=mat('02 exposed brick return',(.30,.15,.079))
steel=mat('03 painted steel',(.29,.36,.36),.35)
shadow=mat('03 recess and dark glazing',(.036,.072,.080),.18,.29)
paving=mat('01 chalky concrete paving',(.28,.25,.19))
soffit=mat('01 unpainted shaded soffit',(.33,.30,.21))
parts={}
def box(name,ax,bx,ay,by,az,bz,m,group='fabric',bevel=.022):
 if min(bx-ax,by-ay,bz-az)<=0: raise ValueError(name)
 bpy.ops.mesh.primitive_cube_add(size=1,location=((ax+bx)/2,(ay+by)/2,(az+bz)/2));o=bpy.context.object
 o.name=name;o.dimensions=(bx-ax,by-ay,bz-az);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(m);o['group']=group
 if bevel:
  b=o.modifiers.new('Subtle arris','BEVEL');b.width=bevel;b.segments=2
  o.modifiers.new('Face normals','WEIGHTED_NORMAL')
 parts[name]=(ax,bx,ay,by,az,bz,group)
 return o
def panel(name,a,b,base,top):
 for i,x in enumerate([a,b]):box(f'{name} jamb {i}',x-.033,x+.033,-.095,-.025,base,top,steel,'gate')
 n=10
 for i in range(n):
  x=a+(b-a)*i/(n-1)
  box(f'{name} upright {i}',x-.011,x+.011,-.076,-.043,base-.002,top+.002,steel,'gate',bevel=0)
 for j in range(8):
  z=base+(top-base)*j/7
  box(f'{name} crossing {j}',a-.004,b+.004,-.049,-.030,z-.01,z+.01,steel,'gate',bevel=0)
W,D=12.2,17.2
levels=(2.94,5.73,8.47,11.19)
roof=14.03
# Axis and scale estimates are in the evidence ledger. Road is negative Y.
box('plot apron',-.75,13,-2.45,17.45,-.18,-.012,paving,'site')
box('street paving',-13,20,-11,-2.45,-.23,-.025,paving,'context')
box('garage parking slab',.22,11.99,.16,8.09,-.02,.035,paving,'ground')
box('right photographed brick return',11.83,12.2,.02,8.08,-.025,2.82,darkbrick,'ground')
for k,z in enumerate([.19+i*.17 for i in range(15)]):
 box(f'brick mortar right return {k}',12.198,12.208,.03,7.85,z-.009,z+.009,soffit,'surface',0)
box('left ground flank',0,.30,0,8.08,-.025,2.82,soffit,'ground')
box('back half abstracted at ground',.004,W-.004,8.05,D-.015,-.025,2.82,plaster,'unverified')
for i,(x,y) in enumerate([(4.55,3.8),(8.65,3.8),(4.55,7.3),(8.65,7.3)]):
 box(f'plan-visible support diagram {i}',x-.15,x+.15,y-.16,y+.16,.025,2.82,plaster,'ground')
for i in range(12):
 z=.055+i*.173;y=4.95+i*.20
 box(f'entry core stair tread {i}',9.08,10.54,y,y+.197,.026,z+.12,soffit,'ground')
for i,(a,b) in enumerate([(.35,3.75),(3.86,10.44),(10.56,11.81)]):
 for x in [a,b]:
  box(f'photographed gate panel {i} stile {x}',x-.045,x+.045,-.115,-.015,.08,2.45,steel,'gate')
 for j in range(10):
  z=.18+j*.22
  holes={1:(9.40,10.42),2:(10.60,11.75)}
  lo,hi=holes.get(i,(0,0))
  ranges=[(a+.04,lo),(hi,b-.04)] if i in holes and .34<z+.155 and z<1.50 else [(a+.04,b-.04)]
  for k,(lo,hi) in enumerate(ranges):
   if hi>lo:box(f'gate panel {i} slat {j}.{k}',lo,hi,-.104,-.031,z,z+.155,steel,'gate',.008)
box('gate continuous photographed bottom bar',.27,11.86,-.108,-.022,.09,.16,steel,'gate')
box('gate upper rail',.27,11.86,-.10,-.008,2.43,2.50,steel,'gate')
box('photographed gate lintel',.08,12.13,-.185,.42,2.54,2.89,plaster,'ground')
for i,(x,X) in enumerate([(.01,.29),(11.84,12.16)]):box(f'painted street jamb {i}',x,X,-.135,.16,-.032,2.56,plaster,'ground')
panel('right gridded inset A',9.40,10.42,.34,1.50)
panel('right gridded inset B',10.60,11.75,.34,1.50)
def window(name,a,b,y,base,top,divs,wrap=False):
 box(name+' recessed pane',a,b,y+.035,y+.062,base,top,shadow,'fittings',0)
 for i in range(divs+1):
  x=a+(b-a)*i/divs;box(name+f' mullion {i}',x-.028,x+.028,y-.025,y+.042,base-.012,top+.012,steel,'fittings',.004)
 for j,z in enumerate((base,base+.35,base+(top-base)*.64,top)):
  box(name+f' crosspiece {j}',a+.006,b-.006,y-.019,y+.046,z-.019,z+.019,steel,'fittings',.004)
 for j,z in enumerate([base+.48,base+.67,base+.86]):
  box(name+f' external grille {j}',a,b,y-.075,y-.019,z-.009,z+.009,steel,'fittings',0)
 if wrap:
  for j,z in enumerate([base,base+.35,base+(top-base)*.64,top]):
   box(name+f' side return crosspiece {j}',b+.034,b+.072,y+.096,y+.784,z-.019,z+.019,steel,'fittings',.004)
  box(name+' corner glass return',b+.037,b+.053,y+.09,y+.79,base,top,shadow,'fittings',0)
  for j,v in enumerate((.25,.88)):
   box(name+f' return jamb {j}',b+.032,b+.074,v-.025,v+.025,base-.009,top+.009,steel,'fittings',.004)
for i,z in enumerate(levels):
 top=(levels+(roof,))[i+1]
 a,b=(3.53,6.72) if i<2 else (4.10,6.96)
 left=(.30,1.55) if i<2 else (1.73,2.92)
 right=(10.13,12.04) if i<2 else (7.13,9.14)
 box(f'floor {i+1} continuous band',-.07,12.29,-.13,D,z-.165,z+.052,blue)
 box(f'floor {i+1} front ceiling',.04,12.16,-.02,D-.035,top-.22,top-.12,soffit)
 box(f'floor {i+1} side left',.0,.24,.24,D-.012,z+.04,top-.15,plaster,'unverified')
 box(f'floor {i+1} side right',11.94,12.196,.88 if i<2 else .24,D-.012,z+.04,top-.15,plaster,'unverified')
 box(f'floor {i+1} back wall',.21,11.97,D-.19,D-.005,z+.04,top-.15,plaster,'unverified')
 cursor=.03
 for k,(x0,x1) in enumerate([left,(a,b),right]):
  if x0-cursor>.03:box(f'floor {i+1} plaster bay {k}',cursor,x0,.03,.27,z+.04,top-.15,plaster)
  cursor=x1
 if W-cursor>.03:box(f'floor {i+1} final bay',cursor,W,.03,.27,z+.04,top-.15,plaster)
 for side,(x0,x1) in [('left',left),('right',right)]:
  window(f'floor {i+1} {side}',x0+.02,x1-.02,.12,z+.46,top-.29,2,side=='right' and i<2)
  for part,low,high in [('sill',z+.04,z+.454),('head',top-.283,top-.205)]:
   box(f'floor {i+1} {side} {part}',x0-.012,x1+.012,.025,.20,low,high,plaster,bevel=.008)
   if side=='right' and i<2:
    box(f'floor {i+1} corner {part}',11.965,12.134,.24,.909,low,high,plaster,'unverified',.008)
 box(f'baranda {i+1} slab',a-.12,b+.045,-.88,1.21,z-.07,z+.08,soffit)
 box(f'baranda {i+1} front parapet',a+.09,b-.06,-.851,-.68,z+.075,z+(.78 if i<2 else .48),plaster)
 box(f'baranda {i+1} thin coping',a+.07,b-.04,-.872,-.66,z+(.775 if i<2 else .475),z+(.83 if i<2 else .53),rust)
 for j in range(3 if i>=2 else 1):
  h=z+(.60+j*.12 if i>=2 else .95)
  box(f'baranda {i+1} metal rail {j}',a+.08,b-.05,-.82,-.78,h,h+.033,steel,bevel=.003)
 for x in (a+.10,b-.08):
  box(f'baranda {i+1} rail support {x}',x-.018,x+.018,-.829,-.773,z+.39,z+.99,steel,bevel=.004)
 window(f'baranda {i+1} recessed door',a+.28,b-.23,1.035,z+.14,top-.29,2)
 # Inferred closures around the recessed pane, not a floor plan or access route.
 for side,x0,x1 in [('left',a-.065,a+.079),('right',b-.065,b+.065)]:
  box(f'baranda {i+1} {side} return',x0,x1,.235,1.16,z+.059,top-.196,plaster,'unverified',.012)
 for part,x0,x1,low,high in [('left jamb',a+.035,a+.269,z+.065,top-.205),('right jamb',b-.219,b-.035,z+.065,top-.205),('threshold',a+.25,b-.20,z+.058,z+.135),('head',a+.25,b-.20,top-.283,top-.198)]:
  offset=.007 if part in ('threshold','head') else 0
  box(f'baranda {i+1} recess {part}',x0,x1,1.05-offset,1.206-offset,low,high,plaster,'unverified',.006)
fin=box('salmon upper masonry fin',2.91,3.89,-.35,.46,8.47,14.63,rust)
for vertex in fin.data.vertices:
 if vertex.co.z>0:vertex.co.z-=.37*(vertex.co.x+.49)/.98
for i in range(18):
 z=8.55+.31*i
 box(f'fin coursing {i}',2.93,3.87,-.357,-.347,z,z+.015,soffit,bevel=0)
box('upper canopy',3.59,7.04,-1.06,.52,13.71,13.93,soffit)
for i in range(15):
 x=3.65+.222*i
 box(f'upper canopy visible rib {i}',x,x+.071,-1.03,.45,13.53,13.72,soffit,bevel=.007)
box('roof slab',-.03,12.22,.01,17.24,13.84,14.07,plaster)
for n,a,b,c,d in [('front left',0,3.60,.03,.21),('front right',7.03,12.21,.03,.21),('left',.003,.21,.178,17.046),('right',12,12.207,.178,17.046),('rear',.18,12.03,17,17.22)]:
 box('roof parapet '+n,a,b,c,d,14.055,14.59,plaster,'unverified' if n in ('left','right','rear') else 'fabric')
for x in (.27,7.07,11.69):
 box(f'roof rail end {x}',x-.047,x+.047,-.015,.07,14.56,15.05,steel)
for z in (14.67,14.92):
 box(f'front top rail {z}',7.07,11.69,.01,.047,z,z+.035,steel,bevel=.003)
for camname, p, t, lens in [('Street',(14,-17,2.55),(6.04,.40,7.48),34),('Gate',(12,-13,2.05),(6.05,.90,2.95),37)]:
 bpy.ops.object.camera_add(location=p);o=bpy.context.object;o.name=camname;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler();o.data.lens=lens
s=bpy.context.scene
s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.72,.91,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.47
bpy.ops.object.light_add(type='SUN',rotation=(.45,-.56,-.55));bpy.context.object.data.energy=2.8;bpy.context.object.data.angle=.18
s.render.engine='CYCLES';s.cycles.samples=60;s.cycles.use_denoising=False
s.render.resolution_x=1000;s.render.resolution_y=900;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.camera=bpy.data.objects['Street']
s['verification']='Figure proportions and photographed elements; metric scale and hidden details unverified'
s['source']='Mamun Rashid, Housing at Uttara Model Town in Dhaka City, figs 6–9'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'model/uttara-walkup.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in s.objects:
 if o.type=='MESH' and o.get('group') not in {'context'}:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(root/'model/uttara-walkup.glb'),export_format='GLB',use_selection=True,export_apply=True)
import json
(root/'model/parts.json').write_text(json.dumps(parts,indent=1)+'\n')
if 'render' in sys.argv[sys.argv.index('--')+2:]:
 for name in ('Street','Gate'):
  s.camera=bpy.data.objects[name];s.render.filepath=str(root/'model'/f'{name.lower()}.png');bpy.ops.render.render(write_still=True)
  poster=Path(s.render.filepath)
  data=poster.read_bytes();parts=[data[:8]];pos=8
  while pos<len(data):
   size,kind=struct.unpack_from('>I4s',data,pos);end=pos+size+12
   if kind not in (b'eXIf',b'tEXt',b'iTXt',b'zTXt'):parts.append(data[pos:end])
   pos=end
  poster.write_bytes(b''.join(parts))
