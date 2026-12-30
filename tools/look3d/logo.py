import sys;from lib import *
Q=len(sys.argv)>1 and sys.argv[1]=='q'
S=reset(1024 if not Q else 512,1024 if not Q else 512,260 if not Q else 48,True,-.05);bg((.7,.78,.76),.6)
M=mats();green,_=mat('enamel','#086a31',0,.2,Coat_Weight=1,Coat_Roughness=.03)
rounded(3.0,3.0,.72,.42,.11,green,-.66);rounded(3.07,3.07,.75,.14,.05,M['gold'],-.86)
h=hourglass(M,.62,.14,scale=1.13);h.rotation_euler=(math.radians(-90),0,0)
c=coinobj(M['gold'],.27);c.location=(0,-.565,.12);c.rotation_euler=(math.radians(-10),math.radians(10),0)
area((-2.6,3.2,4.2),(0,0,0),2.6,420,'#fff4df');area((3.4,.6,3.2),(0,0,0),1.2,90,'#cfe8ff',3.4);area((0,-3.6,2.6),(0,0,0),2.4,46,'#ffd9a0');area((-3.2,-.6,1.6),(0,0,-.2),.5,40,'#ffffff',3)
camera((0,-.55,9.4),(0,-.005,-.35),ortho=3.2);render('logo_q.png' if Q else 'logo.png')
