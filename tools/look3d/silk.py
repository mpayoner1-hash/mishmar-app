# satin behind the start button: a real cloth hung from gathered points, moved by its own weight and a little wind
import sys;from lib import *
Q='q' in sys.argv;LT='light' in sys.argv
S=reset(1086 if not Q else 543,810 if not Q else 405,140 if not Q else 32,False,.2);bg((.5,.6,.55),.42 if not LT else .9)
nx,ny=240,130;K=13;v=[];f=[]
for j in range(ny):
    for i in range(nx):
        u=i/(nx-1);w=j/(ny-1);x=(u-.5)*5.4+.05*math.sin(u*K*4*math.pi);v.append((x,.13*math.sin(u*K*2*math.pi+.6*math.sin(u*9))*(1-.25*w),2.05-w*4.3))
for j in range(ny-1):
    for i in range(nx-1):a=j*nx+i;f.append((a,a+1,a+nx+1,a+nx))
d=bpy.data.meshes.new('d');d.from_pydata(v,[],f);o=bpy.data.objects.new('d',d);bpy.context.collection.objects.link(o)
g=o.vertex_groups.new(name='pin');g.add([i for i in range(nx) if (i*K*2//nx)%2==0],1,'REPLACE')
c=o.modifiers.new('c','CLOTH').settings;c.quality=6;c.mass=.2;c.tension_stiffness=c.compression_stiffness=15;c.shear_stiffness=5;c.bending_stiffness=.8;c.air_damping=1.5;c.vertex_group_mass='pin'
bpy.ops.object.effector_add(type='TURBULENCE',location=(0,1.5,0));t=bpy.context.object.field;t.strength=9;t.size=1.1;t.noise=1
bpy.ops.object.effector_add(type='WIND',location=(-3,2,-1),rotation=(math.radians(80),0,math.radians(-35)));bpy.context.object.field.strength=16
for q in range(1,(46 if not Q else 40)):S.frame_set(q)
k=o.modifiers.new('sm','SMOOTH');k.factor=.5;k.iterations=8;o.modifiers.new('s','SUBSURF').render_levels=1;smooth(o)
m,b=mat('satin','#137a3d' if not LT else '#e6f2ea',0,.34,Sheen_Weight=.35,Sheen_Roughness=.3,Anisotropic=.5);put(o,m)
area((-3.4,-2.6,2.4),(0,0,0),1.4,150 if not LT else 110,'#fff3da');area((3.6,-1.6,-.6),(0,0,0),1.4,40,'#8dffbe' if not LT else '#ffffff')
camera((0,-9,-.1),(0,0,-.1),ortho=3.9);render('silk_light.png' if LT else 'silk.png')
