import sys;from lib import *;from mathutils import noise
Q='q' in sys.argv
S=reset(1500 if not Q else 900,270 if not Q else 162,220 if not Q else 40,False,.1);bg((.02,.09,.045),.5);M=mats();random.seed(4)
def dune(x,y):return .34*noise.noise((x*.42,y*.5,1))+.10*noise.noise((x*1.3,y*1.3,4))+.018*math.sin(y*19+3.2*noise.noise((x*.8,y*.8,2)))-.05*y
nx,ny=420,150;v=[];f=[]
for j in range(ny):
    for i in range(nx):x=-7+14*i/(nx-1);y=-2.2+6.2*j/(ny-1);v.append((x,y,dune(x,y)))
for j in range(ny-1):
    for i in range(nx-1):a=j*nx+i;f.append((a,a+1,a+nx+1,a+nx))
d=bpy.data.meshes.new('d');d.from_pydata(v,[],f);o=bpy.data.objects.new('d',d);bpy.context.collection.objects.link(o)
sd,b=mat('sd','#d9860f',.25,.45);bump(sd,b,260,.9,dist=.01);put(o,sd);smooth(o)
base=coinobj(M['gold'],.34);me=base.data;bpy.data.objects.remove(base)
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
def C(x,y,z,r):
    c=bpy.data.objects.new('c',me);bpy.context.collection.objects.link(c);c.location=(x,y,z);c.rotation_euler=r;return c
for x,y,r in((-2.5,.1,(1.25,.35,.3)),(-1.75,-.35,(.35,-.3,0)),(-.75,.25,(1.45,-.25,-.35)),(.15,-.3,(.5,.4,0)),(.95,.2,(1.3,.3,.5)),(1.9,-.15,(.6,-.4,0)),(2.9,.3,(1.4,.2,-.3)),(-3.4,-.2,(.4,.3,0)),(3.8,-.3,(.5,.2,0)),(-4.6,.3,(1.3,-.3,.2)),(4.8,.2,(1.2,.4,.4))):C(x,y,dune(x,y)+.13,r)
for x,y,z,r in((-1.2,.4,1.12,(1.1,.5,.4)),(.55,.5,1.30,(.9,-.6,.2)),(1.55,.3,.98,(1.5,.4,.9)),(-2.9,.6,1.25,(1.2,-.4,.3))):   # falling coins, blurred by their own speed
    c=C(x,y,z,r);c.keyframe_insert('location',frame=0);c.location.z-=.22;c.rotation_euler.x+=.5;c.keyframe_insert('location',frame=2);c.keyframe_insert('rotation_euler',frame=2)
me2=coinobj(M['gold'],.02).data
for i in range(260):
    c=bpy.data.objects.new('g',me2);bpy.context.collection.objects.link(c);x=random.uniform(-5.5,5.5);y=random.uniform(-1.6,1.6);c.location=(x,y,dune(x,y)+random.uniform(0,.03) if i<150 else random.uniform(.3,1.7));c.rotation_euler=(random.random()*3,random.random()*3,0)
S.frame_set(1)
g,_=mat('wall','#0e7a3a',0,.6);bpy.ops.mesh.primitive_plane_add(size=30,location=(0,7,0),rotation=(math.pi/2,0,0));put(bpy.context.object,g)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,2,2.5));k=bpy.context.object;k.scale=(20,9,7);m=bpy.data.materials.new('fog');m.use_nodes=True;t=m.node_tree;t.nodes.clear();a=t.nodes.new('ShaderNodeVolumePrincipled');a.inputs['Density'].default_value=.035;ou=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(a.outputs[0],ou.inputs['Volume']);put(k,m)
sp=bpy.data.lights.new('s','SPOT');sp.energy=5200;sp.spot_size=.8;sp.spot_blend=.6;sp.color=lin('#fff0d2');sp.shadow_soft_size=.12;so=bpy.data.objects.new('s',sp);so.location=(4.2,2.6,5.2);so.rotation_euler=(Vector((-.2,.2,.4))-so.location).to_track_quat('-Z','Y').to_euler();bpy.context.collection.objects.link(so)
area((-4,-3,3),(0,0,0),2.5,240,'#fff0d0');area((0,3.4,2.2),(0,5,1.5),4,240,'#7dffb0')
c=camera((0,-7.4,1.15),(0,.3,.60),lens=46);c.data.dof.use_dof=True;c.data.dof.focus_distance=7.7;c.data.dof.aperture_fstop=2.4;render('cover.png')
