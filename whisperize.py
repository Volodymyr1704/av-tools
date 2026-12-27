"""whisperize.py in.wav out.wav — шёпот из обычной речи: LPC-огибающая того же голоса + шумовое возбуждение"""
import sys, numpy as np
if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"): raise SystemExit(__doc__)
import soundfile as sf, scipy.signal as ss
from scipy.linalg import solve_toeplitz
a,sr=sf.read(sys.argv[1]); a=a if a.ndim==1 else a.mean(1)
if sr!=24000: a=ss.resample_poly(a,24000//np.gcd(sr,24000),sr//np.gcd(sr,24000)); sr=24000
N=int(0.03*sr); H=N//4; win=np.hanning(N); out=np.zeros(len(a)+N); rng=np.random.default_rng(0); P=24
for i in range(0,len(a)-N,H):
    fr=a[i:i+N]*win; e=np.sqrt(np.mean(fr**2))
    if e<1e-4: continue
    r=np.correlate(fr,fr,"full")[N-1:N+P]; r[0]*=1.0001          # автокорреляционный LPC всегда устойчив
    A=np.r_[1,-solve_toeplitz(r[:P],r[1:P+1])]
    g=np.sqrt(np.mean(ss.lfilter(A,[1],fr)**2))
    y=ss.lfilter([1],A,rng.standard_normal(N)*g)*win
    out[i:i+N]+=y*min(1,1.5*e/(np.sqrt(np.mean(y**2))+1e-9))
out=out[:len(a)]; out=ss.lfilter(*ss.butter(2,[300/(sr/2),7000/(sr/2)],'band'),out)
out*=0.9/np.abs(out).max(); sf.write(sys.argv[2],out,sr)
