import bpy,math,os,random
from mathutils import Vector
def reset(w,h,s,transparent=True,exp=0):
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=s;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.02;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.max_bounces=10;S.cycles.transmission_bounces=10;S.cycles.transparent_max_bounces=10;S.cycles.caustics_refractive=False;S.cycles.caustics_reflective=False
    S.render.resolution_x=w;S.render.resolution_y=h;S.render.film_transparent=transparent;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA'
    vs=[i.identifier for i in S.view_settings.bl_rna.properties['view_transform'].enum_items_static] if hasattr(S.view_settings.bl_rna.properties['view_transform'],'enum_items_static') else []
    for v in('ACES 2.0','ACES 1.3','AgX','Filmic'):
        try:S.view_settings.view_transform=v;break
        except Exception:pass
    S.view_settings.exposure=exp;print('VIEW',S.view_settings.view_transform)
    S.cycles.film_transparent_glass=True;W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;return S
def bg(c,s):
    n=[x for x in bpy.context.scene.world.node_tree.nodes if x.type=='BACKGROUND'];t=bpy.context.scene.world.node_tree
    b=n[0] if n else t.nodes.new('ShaderNodeBackground')
    if not n:t.links.new(b.outputs[0],([x for x in t.nodes if x.type=='OUTPUT_WORLD'] or [t.nodes.new('ShaderNodeOutputWorld')])[0].inputs[0])
    b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=s
def lin(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in(1,3,5))
def mat(name,c,metal=0,rough=.4,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];b.inputs['Base Color'].default_value=(*lin(c),1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m,b
def bump(m,b,scale,strength,kind='ShaderNodeTexNoise',dist=.02):
    t=m.node_tree;n=t.nodes.new(kind);n.inputs['Scale'].default_value=scale;u=t.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=strength;u.inputs['Distance'].default_value=dist;t.links.new(n.outputs[0],u.inputs['Height']);t.links.new(u.outputs[0],b.inputs['Normal']);return n
def put(o,m):o.data.materials.clear();o.data.materials.append(m);return o
def smooth(o):
    for p in o.data.polygons:p.use_smooth=True
    return o
def lathe(pts,m,n=128,name='l'):
    """revolve (r,z) points round the Z axis"""
    v=[];f=[];k=len(pts)
    for i in range(n):
        a=2*math.pi*i/n
        for r,z in pts:v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n):
        for j in range(k-1):f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1))
    d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update();d.validate();o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);put(o,m);smooth(o)
    import bmesh;b=bmesh.new();b.from_mesh(d);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(d);b.free();return o
def area(loc,to,size,e,c='#ffffff',sy=None):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=size;d.color=lin(c)
    if sy:d.shape='RECTANGLE';d.size_y=sy
    o=bpy.data.objects.new('a',d);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.collection.objects.link(o);return o
def camera(loc,to,lens=80,ortho=None,roll=0):
    d=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',d);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();d.lens=lens
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    bpy.context.collection.objects.link(o);bpy.context.scene.camera=o;return o
def rounded(w,h,r,depth,bev,m,z=0,seg=24):
    c=bpy.data.curves.new('r','CURVE');c.dimensions='2D';c.fill_mode='BOTH';s=c.splines.new('POLY');P=[]
    for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for i in range(seg+1):
            a=math.radians(a0+90*i/seg);x,y=math.cos(a),math.sin(a);e=.8;P.append((cx+r*abs(x)**e*(1 if x>=0 else -1),cy+r*abs(y)**e*(1 if y>=0 else -1)))
    s.points.add(len(P)-1)
    for p,q in zip(s.points,P):p.co=(*q,0,1)
    s.use_cyclic_u=True;c.extrude=depth/2-bev;c.bevel_depth=bev;c.bevel_resolution=8;o=bpy.data.objects.new('r',c);bpy.context.collection.objects.link(o);o.location=(0,0,z);c.materials.append(m);return o
def render(f):
    bpy.context.scene.render.filepath=os.path.abspath(f);bpy.ops.render.render(write_still=True)
# profile of the glass: half width at height y in -1..1
def prof(y):
    a=min(1,abs(y)/.86);t=a*a*(3-2*a);return .055+.50*t
def sand_top(l):   # l 0..1 fill of the upper bulb, flat top with a dip
    h=.03+.80*l;P=[(0,max(.0,h-.13))]
    P+=[(prof(h)*.92*i/8,max(.0,h-.13)+.13*(i/8)**1.4) for i in range(1,9)];y=h
    P+=[(prof(h*(1-i/14))*.92,h*(1-i/14)) for i in range(1,15)];return P+[(0,0)]
def sand_bot(l):
    h=-.93+.72*l;P=[(0,h+.17)]+[(prof(h)*.92*i/8,h+.17-.17*(i/8)**1.1) for i in range(1,9)]
    P+=[(prof(h+(-.93-h)*i/12)*.92,h+(-.93-h)*i/12) for i in range(1,13)];return P+[(0,-.93)]
def glassmat(ior=1.18,tint='#f6fffb'):
    m,b=mat('glass',tint,0,0,Transmission_Weight=1,IOR=ior);t=m.node_tree;o=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL'][0];lp=t.nodes.new('ShaderNodeLightPath');tr=t.nodes.new('ShaderNodeBsdfTransparent');mx=t.nodes.new('ShaderNodeMixShader');mt=t.nodes.new('ShaderNodeMath');mt.operation='MAXIMUM'
    t.links.new(lp.outputs['Is Shadow Ray'],mt.inputs[0]);t.links.new(lp.outputs['Is Diffuse Ray'],mt.inputs[1]);t.links.new(mt.outputs[0],mx.inputs[0]);t.links.new(b.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],o.inputs['Surface']);return m
def hourglass(M,top,bot,coin=True,flow=True,scale=1,parent=None):
    """the Yomi hourglass, standing along Z"""
    O=[]
    for s in(1,-1):
        o=lathe([(0,.0),(.60,.0),(.66,.02),(.69,.06),(.69,.13),(.66,.17),(.60,.19),(0,.19)],M['white']);o.scale=(1,1,s);o.location=(0,0,s*.92);O.append(o)
        r=lathe([(.625+.032*math.cos(i*math.pi/8),.032*math.sin(i*math.pi/8)) for i in range(17)],M['gold']);r.location=(0,0,s*.9);O.append(r)
    N=72;out=[(prof(-.93+1.86*i/N),-.93+1.86*i/N) for i in range(N+1)];inn=[(max(.012,r-.04),y) for r,y in reversed(out)];O.append(lathe(out+inn+[out[0]],M['glass']))
    if top>.01:O.append(lathe(sand_top(top),M['sand']))
    if bot>.0:O.append(lathe(sand_bot(bot),M['sand']))
    if flow:O.append(lathe([(0,-.8),(.017,-.8),(.017,.05),(0,.05)],M['sand'],24))
    e=bpy.data.objects.new('hg',None);bpy.context.collection.objects.link(e)
    for o in O:o.parent=e
    e.scale=(scale,)*3;return e
def mats():
    M={};M['white'],_=mat('porcelain','#fbfcf8',0,.22,Coat_Weight=1,Coat_Roughness=.05);M['gold'],_=mat('gold','#ffb52e',1,.18);M['sand'],b=mat('sand','#ffb014',.15,.5,Emission_Color=(*lin('#ff9a00'),1),Emission_Strength=.2);bump(M['sand'],b,85,.7,dist=.012);M['glass']=glassmat();return M
def coinobj(m,R=.225):
    k=R/.225;return lathe([(r*k,z*k) for r,z in[(0,.026),(.10,.026),(.11,.036),(.125,.036),(.135,.026),(.165,.026),(.175,.048),(.215,.048),(.225,.038),(.225,-.038),(.215,-.048),(0,-.048)]],m)
