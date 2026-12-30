import sys;from lib import *
Q='q' in sys.argv
for n,c in(('green','#0a7a38'),('red','#b5121b')):
    S=reset(640 if not Q else 420,640 if not Q else 420,200 if not Q else 40,True,-.05);bg((.6,.7,.68),.5);M=mats()
    en,_=mat('en',c,0,.22,Coat_Weight=1,Coat_Roughness=.05);dk,_=mat('dk','#0a120d',.3,.35)
    br,b=mat('br','#ffc25a',1,.24);b.inputs['Anisotropic'].default_value=.7
    lathe([(1.18,-.1),(1.20,.02),(1.24,.08),(1.30,.10),(1.36,.08),(1.40,.02),(1.41,-.1)],br,220);lathe([(1.08,-.06),(1.19,-.06)],dk,200)
    lathe([(0,.085),(.5,.09),(.8,.115),(.96,.135),(1.03,.125),(1.085,.075),(1.105,-.05)],en,220)
    area((-2.2,2.9,3.6),(0,0,0),1.8,190,'#fff3dc');area((2.8,-1.8,2.6),(0,0,0),1.2,34,'#bfe4ff');area((0,3.6,1.3),(0,.6,0),.5,70,'#ffffff',3.2)
    camera((0,0,9),(0,0,0),ortho=2.9);render(f'btn_{n}.png')
S=reset(240,240,160 if not Q else 40,True,-.1);bg((.6,.7,.68),.5);t,_=mat('t','#0b4a26',0,.28,Coat_Weight=1,Coat_Roughness=.08);rounded(3,3,.92,.4,.13,t,-.2);area((-2.2,2.9,3.4),(0,0,0),2,170,'#fff3dc');area((2.8,-1.8,2.6),(0,0,0),1.2,30,'#bfe4ff');camera((0,0,9),(0,0,0),ortho=3.02);render('tile.png')
