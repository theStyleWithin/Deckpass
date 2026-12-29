import numpy as np, lameenc, os, sys
SR=44100; rng=np.random.default_rng(11)
here=os.path.dirname(os.path.abspath(__file__))
def hz(m): return 440*2**((m-69)/12)
def T(sec): return np.arange(int(sec*SR))/SR
def lowpass(x,cut):
    f=np.fft.rfft(x); w=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(f/np.sqrt(1+(w/cut)**4),len(x))
def keys(m,dur):
    t=T(dur); wob=1+0.0025*np.sin(2*np.pi*4.3*t)
    p=2*np.pi*hz(m)*np.cumsum(wob)/SR
    s=np.sin(p+0.9*np.exp(-t*3)*np.sin(p))+0.18*np.sin(2*p)*np.exp(-t*4)
    return s*np.minimum(1,t/0.012)*np.exp(-t*1.1)*np.minimum(1,(dur-t)/0.08)
def bass(m,dur):
    t=T(dur); p=2*np.pi*hz(m)*t
    return (np.sin(p)+0.2*np.sin(2*p))*np.minimum(1,t/0.02)*np.exp(-t*1.6)*np.minimum(1,(dur-t)/0.05)
def kick():
    t=T(0.35); return np.sin(2*np.pi*(48*t+(90/30)*(1-np.exp(-t*30))))*np.exp(-t*11)
def snare():
    t=T(0.25); n=lowpass(rng.standard_normal(len(t)),5000)
    return (n*0.8+0.4*np.sin(2*np.pi*185*t))*np.exp(-t*18)
def hat():
    t=T(0.08); n=rng.standard_normal(len(t)); return (n-lowpass(n,6000))*np.exp(-t*70)
def bell(m,dur):
    t=T(dur); f=hz(m)
    s=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*d) for r,a,d in ((1,1,2.2),(2.76,.35,4),(5.4,.12,7)))
    return s*np.minimum(1,t/0.004)*np.minimum(1,(dur-t)/0.08)
def jingle():
    t=T(0.14); n=rng.standard_normal(len(t))
    return (n-lowpass(n,8000))*(0.5+0.5*np.abs(np.sin(2*np.pi*31*t)))*np.exp(-t*24)
def harp(m,dur):
    t=T(dur); f=hz(m)
    s=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*d) for r,a,d in ((1,1,2.6),(2,.42,4.5),(3,.2,6.5),(4,.08,9)))
    return s*np.minimum(1,t/0.003)*np.minimum(1,(dur-t)/0.08)
def flute(m,dur):
    t=T(dur); vib=1+0.006*np.sin(2*np.pi*5.1*t)*np.minimum(1,t/0.4)
    p=2*np.pi*hz(m)*np.cumsum(vib)/SR
    breath=lowpass(rng.standard_normal(len(t)),3000)*0.05
    s=np.sin(p)+0.16*np.sin(2*p)+0.04*np.sin(3*p)+breath
    return s*np.minimum(1,t/0.07)*np.minimum(1,(dur-t)/0.14)
def pad(m,dur):
    t=T(dur); f=hz(m)
    s=sum(np.sin(2*np.pi*f*r*t) for r in (0.997,1.0,1.003))/3
    return s*np.minimum(1,t/0.9)*np.minimum(1,(dur-t)/0.9)
def add(mix,sound,at,gain):
    i=int(at*SR)%len(mix)
    idx=(i+np.arange(len(sound)))%len(mix)   # tails wrap, so the loop is seamless
    np.add.at(mix,idx,sound*gain)
def track(name,bpm,chords,melody,rain,loops=2,bells=False,sleigh=False,fantasy=False):
    if sys.argv[1:] and name not in sys.argv[1:]: return
    beat=60/bpm; bar=4*beat; n=len(chords)*2
    total=int(n*bar*SR)
    music=np.zeros(total); drums=np.zeros(total); low=np.zeros(total); lead=np.zeros(total)
    for b in range(n):
        root,notes=chords[b%len(chords)]; s=b*bar
        for k,m in enumerate(notes):
            add(music,keys(m,bar*0.95),s+k*0.018,0.16)
            add(music,keys(m,beat*1.3),s+2.5*beat+k*0.012,0.07)
        add(low,bass(root,beat*1.8),s,0.42); add(low,bass(root+7,beat*0.9),s+2.5*beat,0.24)
        if fantasy:                                     # strings underneath, a harp rolling over them
            for m in notes: add(music,pad(m,bar),s,0.045)
            roll=[notes[0],notes[1],notes[2],notes[3],notes[0]+12,notes[3],notes[2],notes[1]]
            for i,m in enumerate(roll): add(music,harp(m+12,beat*1.6),s+i*beat/2+(0.08*beat if i%2 else 0),0.065)
        for at in (0,2.5): add(drums,kick(),s+at*beat,0.55)
        for at in (1,3): add(drums,snare(),s+at*beat+0.012,0.22)
        for i in range(8):
            swing=0.16*beat if i%2 else 0
            add(drums,hat(),s+i*beat/2+swing,0.05 if i%2 else 0.085)
        if b>=len(chords):
            for at,m,ln in melody[b%len(chords)]:
                add(lead,(flute if fantasy else bell if bells else keys)(m,ln*beat),s+at*beat+0.02,0.1 if fantasy else 0.09 if bells else 0.13)
        if sleigh:
            for i in range(4): add(drums,jingle(),s+i*beat,0.07)
    mix=lowpass(music,3200)+low+lowpass(drums,7000)+lowpass(lead,3800)
    crackle=np.zeros(total)
    for i in rng.integers(0,total-40,int(total/SR*9)):
        crackle[i:i+30]+=rng.standard_normal()*np.exp(-np.arange(30)/6)
    mix+=crackle*0.018+lowpass(rng.standard_normal(total),9000)*0.003
    if rain: mix+=lowpass(rng.standard_normal(total),2500)*rain
    mix=np.tanh(mix*1.1); mix*=0.85/np.max(np.abs(mix))
    out=np.tile(mix,loops); fade=int(SR*2)
    out[:int(SR*.05)]*=np.linspace(0,1,int(SR*.05)); out[-fade:]*=np.linspace(1,0,fade)
    enc=lameenc.Encoder(); enc.set_bit_rate(192); enc.set_in_sample_rate(SR); enc.set_channels(1); enc.set_quality(2)
    data=enc.encode((out*32767).astype(np.int16).tobytes())+enc.flush()
    open(f'{here}/{name}.mp3','wb').write(data)
    print(name,f'{len(out)/SR:.1f}s peak {np.max(np.abs(out)):.2f} rms {np.sqrt(np.mean(out**2)):.3f} {len(data)//1024}KB')
# 1: warm and slow
track('rainy-window',74,
 [(38,[53,57,60,64]),(43,[53,59,64,69]),(36,[52,55,59,62]),(45,[55,60,64,67])],
 [[(0,76,1.5),(1.5,72,1),(3,69,1)],[(0.5,71,1.5),(2,74,2)],[(0,71,1),(1,67,1),(2.5,64,1.5)],[(0,69,3)]],0.035)
# 2: a bit brighter
track('morning-pour',86,
 [(41,[57,60,64,67]),(40,[55,59,62,66]),(38,[53,57,60,64]),(36,[52,55,59,62])],
 [[(0,72,.75),(.75,76,.75),(2,79,1.5)],[(0,78,1),(1.5,74,2)],[(0,77,.75),(1,72,1),(2.5,76,1)],[(0,74,1),(1,71,2.5)]],0)
# 3: late night
track('last-table',66,
 [(33,[55,60,64,71]),(38,[53,57,60,64]),(43,[53,57,59,64]),(36,[52,55,59,64])],
 [[(1,76,2.5)],[(0,77,1),(2,74,2)],[(1,71,1),(2,69,2)],[(0,67,3.5)]],0.02)
# one for each season
track('first-snow',70,
 [(36,[55,59,64,67]),(33,[55,60,64,69]),(41,[57,60,64,69]),(43,[55,59,62,65])],
 [[(0,79,1.5),(2,76,1.5)],[(0.5,72,1),(2,76,2)],[(0,81,1),(1.5,77,1),(3,76,1)],[(0,74,3)]],0,bells=True)
track('petal-walk',88,
 [(43,[55,59,62,66]),(40,[55,59,62,64]),(36,[52,55,59,64]),(38,[54,57,60,64])],
 [[(0,74,.75),(.75,78,.75),(1.5,79,1),(3,83,1)],[(0,79,1),(1.5,76,1),(3,71,1)],[(0,76,.75),(1,79,.75),(2,84,1.5)],[(0,81,1),(1.5,78,2)]],0)
track('sunny-iced',92,
 [(38,[57,61,64,66]),(43,[55,59,62,66]),(35,[54,57,61,64]),(45,[55,57,61,64])],
 [[(0,78,.5),(.5,81,.5),(1.5,85,1),(3,81,.75)],[(0.5,83,1),(2,78,1.5)],[(0,76,.75),(.75,78,.75),(2.5,81,1)],[(0,80,1),(1.5,76,2)]],0)
track('leaf-fall',72,
 [(40,[55,59,62,67]),(36,[55,59,64,67]),(33,[55,60,64,67]),(35,[54,57,62,65])],
 [[(0,71,2),(2.5,67,1)],[(0,72,1),(1.5,76,2)],[(0.5,69,1),(2,72,1.5)],[(0,66,1.5),(2,71,1.5)]],0.03)
# and the holidays, with tunes of our own
track('sleigh-lights',84,
 [(41,[57,60,64,65]),(38,[57,60,62,65]),(46,[58,62,65,69]),(36,[58,60,64,67])],
 [[(0,81,.75),(1,81,.75),(2,84,1),(3,81,1)],[(0,77,1),(1.5,74,.5),(2,77,2)],[(0,82,.75),(1,81,.75),(2,77,1.5)],[(0,79,1),(1,76,1),(2,72,2)]],0,bells=True,sleigh=True)
track('pumpkin-hour',68,
 [(38,[53,57,62,64]),(34,[53,58,62,65]),(43,[55,58,62,65]),(33,[55,57,61,64])],
 [[(0,74,1),(1,77,.5),(1.5,76,.5),(2,69,1.5)],[(0,77,1),(2,74,1),(3,70,1)],[(0,70,.5),(.5,74,.5),(1,79,2)],[(0,73,1),(1.5,76,.5),(2,69,2)]],0.02,bells=True)
track('new-year-sparks',90,
 [(36,[52,55,59,62]),(40,[55,59,62,67]),(41,[57,60,64,67]),(43,[59,62,65,69])],
 [[(0,72,.5),(.5,76,.5),(1,79,.5),(1.5,84,1.5)],[(0,83,1),(1.5,79,1),(3,76,1)],[(0,81,.5),(.5,84,.5),(1,88,2)],[(0,86,1),(1.5,83,.5),(2,79,2)]],0,bells=True)
track('sweet-on-you',66,
 [(39,[55,58,62,63]),(36,[55,58,60,63]),(44,[56,60,63,67]),(46,[56,58,62,65])],
 [[(0,75,1.5),(2,79,1.5)],[(0.5,77,1),(2,75,1),(3,72,1)],[(0,80,1),(1.5,79,.5),(2,75,2)],[(0,74,1),(1,77,1),(2,70,2)]],0,bells=True)
# and fantasy land: a harp, a flute and strings over the same soft beat
track('floating-isles',72,
 [(41,[57,60,64,67]),(43,[59,62,64,67]),(40,[55,59,62,64]),(45,[55,60,64,69])],
 [[(0,81,1.5),(1.5,84,.5),(2,88,2)],[(0,86,1),(1.5,83,1),(3,79,1)],[(0,83,1.5),(2,79,.5),(2.5,76,1.5)],[(0,81,3.5)]],0,fantasy=True)
track('lantern-village',80,
 [(38,[53,57,60,64]),(43,[55,59,62,65]),(36,[52,55,59,64]),(33,[55,57,60,64])],
 [[(0,74,.75),(.75,77,.75),(1.5,81,1.5),(3,79,1)],[(0,79,1),(1,74,1),(2.5,77,1.5)],[(0,76,.75),(.75,79,.75),(1.5,83,1.5)],[(0,81,1),(1.5,76,2)]],0,fantasy=True)
track('mirror-lake',64,
 [(40,[55,59,62,67]),(36,[55,59,64,66]),(43,[54,59,62,67]),(38,[54,57,62,64])],
 [[(0,79,2),(2.5,83,1.5)],[(0.5,78,1.5),(2,76,2)],[(0,74,1),(1,79,1),(2,83,2)],[(0,81,3)]],0.02,fantasy=True)
