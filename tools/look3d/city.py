# the cover: a procedural night city. Interior-mapped windows, instanced towers, car-following traffic, fog, wet road
import sys;from lib import *
Q='q' in sys.argv;W0,H0,SP=(1500,270,200) if not Q else (900,162,36)
S=reset(W0,H0,SP,False,.25);bg((.006,.05,.03),.5);M=mats();random.seed(11)
def nodes(m):
    t=m.node_tree
    def N(k,op=None,**i):
        n=t.nodes.new(k)
        if op:n.operation=op
        for a,v in i.items():
            s=n.inputs[int(a[1:])]
            if hasattr(v,'node'):t.links.new(v,s)
            else:s.default_value=v
        return n
    return t,N
def facade(name,wall,glow):
    m,b=mat(name,wall,.1,.35);t,N=nodes(m);V='ShaderNodeVectorMath';A='ShaderNodeMath'
    g=N('ShaderNodeNewGeometry');tc=N('ShaderNodeTexCoord')
    def obj(v):n=N('ShaderNodeVectorTransform',_0=v);n.vector_type='VECTOR';n.convert_from='WORLD';n.convert_to='OBJECT';return n.outputs[0]
    d=N(V,'SCALE',_0=obj(g.outputs['Incoming']));d.inputs['Scale'].default_value=-1;d=d.outputs[0];nrm=obj(g.outputs['Normal'])
    e=N(V,'SCALE',_0=d);e.inputs['Scale'].default_value=.004
    p=N(V,'ADD',_0=tc.outputs['Object'],_1=e.outputs[0]).outputs[0];u=N(V,'DIVIDE',_0=p,_1=(.25,.25,.25)).outputs[0]
    cell=N(V,'FLOOR',_0=u).outputs[0];f=N(V,'SUBTRACT',_0=u,_1=cell).outputs[0]
    sg=N(V,'SIGN',_0=d).outputs[0];wallp=N(V,'MULTIPLY_ADD',_0=sg,_1=(.5,.5,.5),_2=(.5,.5,.5)).outputs[0]
    T=N(V,'DIVIDE',_0=N(V,'SUBTRACT',_0=wallp,_1=f).outputs[0],_1=d).outputs[0];s=N('ShaderNodeSeparateXYZ',_0=T)
    mn=N(A,'MINIMUM',_0=N(A,'MINIMUM',_0=s.outputs[0],_1=s.outputs[1]).outputs[0],_1=s.outputs[2]).outputs[0]
    sc=N(V,'SCALE',_0=d);t.links.new(mn,sc.inputs['Scale']);hit=N(V,'ADD',_0=f,_1=sc.outputs[0]).outputs[0];hz=N('ShaderNodeSeparateXYZ',_0=hit).outputs[2]
    oi=N('ShaderNodeObjectInfo');seed=N(V,'ADD',_0=cell,_1=oi.outputs['Location']).outputs[0];wn=N('ShaderNodeTexWhiteNoise',_0=seed);rnd=wn.outputs[0];rc=N('ShaderNodeSeparateXYZ',_0=wn.outputs[1])
    lit=N(A,'GREATER_THAN',_0=rnd,_1=.70).outputs[0]
    ramp=N('ShaderNodeValToRGB',_0=rc.outputs[1]);r=ramp.color_ramp;r.elements[0].color=(*lin('#ffb347'),1);r.elements[1].color=(*lin('#ffe2a8'),1);x=r.elements.new(.8);x.color=(*lin(glow),1)
    shade=N(A,'MULTIPLY_ADD',_0=hz,_1=.9,_2=.25).outputs[0]                                  # the lamp is on the ceiling
    # frame: only the two directions that lie in this wall
    ab=N(V,'ABSOLUTE',_0=N(V,'SUBTRACT',_0=f,_1=(.5,.5,.5)).outputs[0]).outputs[0];an=N(V,'ABSOLUTE',_0=nrm).outputs[0]
    ed=N('ShaderNodeSeparateXYZ',_0=N(V,'SUBTRACT',_0=ab,_1=an).outputs[0]);mx=N(A,'MAXIMUM',_0=N(A,'MAXIMUM',_0=ed.outputs[0],_1=ed.outputs[1]).outputs[0],_1=ed.outputs[2]).outputs[0]
    win=N(A,'LESS_THAN',_0=mx,_1=.30).outputs[0];up=N(A,'LESS_THAN',_0=N('ShaderNodeSeparateXYZ',_0=an).outputs[2],_1=.5).outputs[0]
    k=N(A,'MULTIPLY',_0=N(A,'MULTIPLY',_0=win,_1=lit).outputs[0],_1=N(A,'MULTIPLY',_0=shade,_1=up).outputs[0]).outputs[0]
    k=N(A,'MULTIPLY',_0=k,_1=N(A,'MULTIPLY_ADD',_0=rc.outputs[0],_1=1.5,_2=.25).outputs[0]).outputs[0]
    t.links.new(ramp.outputs[0],b.inputs['Emission Color']);t.links.new(k,b.inputs['Emission Strength']);return m
F=[facade('f1','#0d2a1c','#ffcf7a'),facade('f2','#0e1f1a','#9fe8c4'),facade('f3','#1a2a1e','#ffbe5c')]
def box(w,d,h,m):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.data.transform(__import__('mathutils').Matrix.Diagonal((w,d,h,1)));o.data.transform(__import__('mathutils').Matrix.Translation((0,0,h/2)));put(o,m);me=o.data;bpy.data.objects.remove(o);return me
kinds=[(box(w,1.5,h,F[i%3]),w,h) for i,(w,h) in enumerate([(1.5,2.5),(1.5,3.5),(2,3),(1,4.5),(1.5,5.5),(2,2),(1,3.25),(1.5,6.5)])]
def inst(me,x,y,z=0):o=bpy.data.objects.new('i',me);bpy.context.collection.objects.link(o);o.location=(x,y,z);return o
K=.36;n=0
def tower(me,x,y):o=inst(me,x,y,.06);o.scale=(K,)*3;return o
for row in range(7):                                                     # the skyline grows from rules, not by hand
    y=.5+row*1.5;x=-11
    while x<11:
        hill=math.exp(-((x+1.2)/3.6)**2)+.55*math.exp(-((x-5.5)/1.6)**2)
        c=sorted(kinds,key=lambda k:abs(k[2]*K-(.62+1.35*hill)*random.uniform(.35,1.25)*(.6+.09*row)));me,w,h=random.choice(c[:2])
        tower(me,x+w*K/2,y);n+=1;x+=w*K+random.choice((.05,.12,.45,.8))
print('towers',n)
road,b=mat('water','#04100b',.0,.05,Coat_Weight=1,Coat_Roughness=.02);bump(road,b,3.2,.16,dist=.02);bpy.ops.mesh.primitive_plane_add(size=120,location=(0,0,0));put(bpy.context.object,road)
quay,_=mat('quay','#10201a',.2,.5);inst(box(60,14,.06,quay),0,6.85)
rail,_=mat('rail','#ffd9a0',0,.4,Emission_Color=(*lin('#ffb95a'),1),Emission_Strength=9);hm=box(.05,.03,.03,rail);pm=box(.012,.012,.2,quay)
for i in range(60):inst(pm,-11+i*.37,-.1,.06);inst(hm,-11+i*.37,-.1,.26)
# traffic: each car follows the one ahead (intelligent driver model), then is caught mid-move
def lane(k,L=30,v0=2.6):
    P=sorted(random.uniform(0,L) for _ in range(k));P=[p+i*.01 for i,p in enumerate(P)];V=[v0*random.uniform(.6,1) for _ in P]
    for _ in range(900):
        dt=.03;A=[]
        for i in range(k):
            gap=(P[(i+1)%k]-P[i])%L-.75;gap=max(gap,.05);s=.5+V[i]*.6+V[i]*(V[i]-V[(i+1)%k])/2.6;A.append(1.2*(1-(V[i]/v0)**4-(max(s,.1)/gap)**2))
        for i in range(k):V[i]=max(0,V[i]+A[i]*dt);P[i]=(P[i]+V[i]*dt)%L
    return list(zip(P,V))
paint=[mat('c%d'%i,c,.3,.2,Coat_Weight=1)[0] for i,c in enumerate(('#d9e4de','#c9281f','#1d7a3e','#101614'))];gl,_=mat('cg','#0a1512',.2,.08)
hl,_=mat('hl','#ffffff',0,.4,Emission_Color=(1,.93,.78,1),Emission_Strength=60);tl,_=mat('tl','#ff0000',0,.4,Emission_Color=(1,.03,.01,1),Emission_Strength=30)
body=[box(.36,.72,.13,m) for m in paint];cab=box(.29,.36,.1,gl);hb=box(.07,.02,.04,hl);tb=box(.08,.02,.035,tl)
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.6
for Y,s in((.02,1),(.17,-1)):
    for p,v in lane(26,22,2.2):
        x=-11+p;e=bpy.data.objects.new('car',None);bpy.context.collection.objects.link(e);e.location=(x,Y,.06);e.scale=(.42,)*3;e.rotation_euler.z=-math.pi/2 if s>0 else -math.pi/2
        for me,ax,ay,az in((random.choice(body),0,0,.06),(cab,0,-.03*s,.19),(hb,-.12,.365*s,.1),(hb,.12,.365*s,.1),(tb,-.12,-.365*s,.12),(tb,.12,-.365*s,.12)):
            o=inst(me,ax,ay,az);o.parent=e
        e.keyframe_insert('location',frame=0);e.location.x+=s*v*.10;e.keyframe_insert('location',frame=2)
S.frame_set(1)
c0=coinobj(M['gold'],.17);me=c0.data;bpy.data.objects.remove(c0)
for x,y,z,r in((-2.35,-6,1.02,(1.1,.5,.4)),(.55,-6,1.12,(.9,-.6,.2)),(-.9,-6,.62,(1.5,.4,.9)),(-3.3,-6,.50,(1.2,-.4,.3)),(1.5,-6,.72,(1.3,.3,.8)),(2.9,-6,1.05,(1.0,.7,.1)),(-4.1,-6,1.12,(1.3,.7,.1))):
    c=inst(me,x,y,z);c.rotation_euler=r;c.keyframe_insert('location',frame=0);c.location.z-=.10;c.rotation_euler.x+=.4;c.keyframe_insert('location',frame=2);c.keyframe_insert('rotation_euler',frame=2)
S.frame_set(1)
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,14,3));k=bpy.context.object;k.scale=(60,42,9);m=bpy.data.materials.new('fog');m.use_nodes=True;t=m.node_tree;t.nodes.clear();a=t.nodes.new('ShaderNodeVolumePrincipled');a.inputs['Density'].default_value=.055;a.inputs['Color'].default_value=(.55,1,.75,1);a.inputs['Emission Strength'].default_value=.003;a.inputs['Emission Color'].default_value=(.10,.85,.42,1);ou=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(a.outputs[0],ou.inputs['Volume']);put(k,m)
area((-1,10,.6),(-1,4,2.2),9,900,'#2fe58a',3);area((-1.2,1.9,.1),(-1.2,6,1.2),7,160,'#ffc478',.5);area((-3,-9.5,3),(-.5,-6,.8),4,420,'#ffe6bd');area((4,-10,.6),(1.5,-6,.8),4,300,'#ffdca0')
camera((0,-14,.62),(0,0,.80),lens=36*14/15.2);render('city.png')
