import sys;from lib import *
Q='q' in sys.argv
for k in ([0,5,9] if Q else range(10)):
    p=k/9;S=reset(324,324,24 if Q else 90,True,-.05);bg((.7,.78,.76),.6);M=mats();hourglass(M,.80*(1-p)+.0 if p<.99 else 0,.02+.72*p,flow=0<p<.99,scale=1.2)
    area((-2.6,-4.2,3.2),(0,0,0),2.6,420,'#fff4df');area((3.4,-3.2,.6),(0,0,0),1.2,90,'#cfe8ff',3.4);area((0,3,1.5),(0,0,0),2,160,'#ffd9a0');camera((0,-9.4,.9),(0,0,0),ortho=2.95);render(f'live{k}.png')
S=reset(1024 if not Q else 300,1024 if not Q else 300,24 if Q else 220,True,-.05);bg((.7,.78,.76),.6);M=mats();hourglass(M,.62,.14,scale=1.13);c=coinobj(M['gold'],.27);c.location=(0,-.12,-.565);c.rotation_euler=(math.radians(80),0,math.radians(10));area((-2.6,-4.2,3.2),(0,0,0),2.6,420,'#fff4df');area((3.4,-3.2,.6),(0,0,0),1.2,90,'#cfe8ff',3.4);camera((0,-9.4,.55),(0,0,0),ortho=3.2);render('mark.png')
