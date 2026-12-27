"""whisperize.py in.wav out.wav — шёпот из обычной речи: LPC-огибающая того же голоса + шумовое возбуждение"""
import sys, numpy as np, soundfile as sf, librosa, scipy.signal as ss
if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"): raise SystemExit(__doc__)
a,sr=sf.read(sys.argv[1]); a=a if a.ndim==1 else a.mean(1)
N=int(0.03*sr); H=N//4; win=np.hanning(N); out=np.zeros(len(a)+N); rng=np.random.default_rng(0)
for i in range(0,len(a)-N,H):
    fr=a[i:i+N]*win; e=np.sqrt(np.mean(fr**2))
    if e<1e-5: continue
    try: A=librosa.lpc(fr,order=24)
    except Exception: continue
    res=ss.lfilter(A,[1],fr); g=np.sqrt(np.mean(res**2))
    y=ss.lfilter([1],A,rng.standard_normal(N)*g)*win
    out[i:i+N]+=y
out=out[:len(a)]; out=ss.lfilter(*ss.butter(2,[300/(sr/2),7000/(sr/2)],'band'),out)
out*=0.9/np.abs(out).max(); sf.write(sys.argv[2],out,sr)
