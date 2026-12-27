import numpy as np, soundfile as sf, scipy.signal as ss
sr=48000; r=np.random.default_rng(5); T=lambda d:np.arange(int(sr*d))/sr
def bp(x,a,b): return ss.sosfilt(ss.butter(2,[a,b],'band',fs=sr,output='sos'),x)
def save(n,x,p=.8): sf.write(f"sfx/{n}.wav",x/np.abs(x).max()*p,sr)
ph=lambda f:2*np.pi*np.cumsum(f)/sr
t=T(20); w=bp(r.standard_normal(len(t)),250,5000)*(.25+.75*np.sin(np.pi*(t/5.2%1))**3)+.6*bp(r.standard_normal(len(t)),90,500)*(.4+.6*np.sin(np.pi*((t+.6)/5.2%1))**2); save("waves",w,.6)
t=T(.13); save("pop",np.sin(ph(300+900*(t/.13)**.6))*np.exp(-t*26)*np.minimum(1,t/.004))
t=T(.09); save("pop2",np.sin(ph(520+1300*(t/.09)**.6))*np.exp(-t*34)*np.minimum(1,t/.004))
t=T(.8); save("boing",np.sin(ph(170+60*np.exp(-t*3)*np.sin(2*np.pi*13*t)+90*np.exp(-t*8)))*np.exp(-t*4.5)+.3*np.sin(ph(340+120*np.exp(-t*3)*np.sin(2*np.pi*13*t)))*np.exp(-t*6))
t=T(1.6); save("bell",sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f,a,d in [(1046,1,3),(2093,.5,5),(2830,.35,7),(4190,.2,10)]))
t=T(1.1); save("clang",sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f,a,d in [(311,1,4),(748,.8,5),(1213,.7,6),(1879,.5,8),(2777,.4,11)])+.8*bp(r.standard_normal(len(t)),800,6000)*np.exp(-t*60))
t=T(.42); save("buzz",np.tanh(3*(np.sign(np.sin(2*np.pi*118*t))+np.sign(np.sin(2*np.pi*125*t))))*np.minimum(1,(.42-t)/.04)*np.minimum(1,t/.005),.5)
t=T(.35); save("stamp",np.sin(ph(120*np.exp(-t*9)+45))*np.exp(-t*14)+.5*bp(r.standard_normal(len(t)),400,3000)*np.exp(-t*70))
t=T(1.5); save("slide",np.sin(ph(420+900*(t/1.5)**1.5+14*np.sin(2*np.pi*6*t)))*np.minimum(1,t/.05)*np.minimum(1,(1.5-t)/.2)+.05*bp(r.standard_normal(len(t)),900,3000))
t=T(1.1); f=420-240*(t/1.1); save("fall",np.sin(ph(3*f))*np.minimum(1,t/.03)*np.exp(-t*1.2))
t=T(1.0); x=np.zeros(len(t))
for k in range(60):
    i=int(r.uniform(0,.92)*sr); m=int(r.uniform(.003,.02)*sr); x[i:i+m]+=r.standard_normal(m)*np.hanning(m)*r.uniform(.2,1)
save("bag",bp(x,1500,9000))
t=T(1.3); b=np.zeros(len(t))
for k in range(26):
    i=int(k*.05*sr); m=int(.012*sr); b[i:i+m]+=r.standard_normal(m)*np.exp(-np.arange(m)/sr*350)
save("teeth",bp(b,1800,6000),.6)
t=T(1.4); save("yawn",sum(np.sin(ph(h*(200+70*np.sin(np.pi*np.minimum(1,t/.9))-50*t)))/h**1.4*(1+.5*np.sin(h)) for h in range(1,9))*np.sin(np.pi*t/1.4)**1.2,.5)
t=T(1.5); u=t/1.5; x=r.standard_normal(len(t)); y=sum(bp(x,f,f*1.5)*np.exp(-((u-c)/.22)**2) for f,c in [(250,.15),(500,.35),(1000,.55),(2000,.75),(3500,.92)]); save("slide",y*np.minimum(1,(1.5-t)/.15))
t=T(1.1); x=bp(r.standard_normal(len(t)),900,7000); g=np.interp(t,np.linspace(0,1.1,45),r.uniform(.05,1,45)**2); save("bag",x*g*np.minimum(1,t/.05)*np.minimum(1,(1.1-t)/.3),.6)
