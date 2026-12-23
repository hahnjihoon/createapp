import json, math, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_500'
out=ep/'audio'
source=out/'voice_02'
ff=str(base/'.tools/bin/ffmpeg.exe')
rng=np.random.default_rng(500)
fs=48000
clock=np.arange(fs*60)/fs
music=np.zeros((len(clock),2))
fx=np.zeros_like(music)
voice,rate=sf.read(out/'voice_timeline.wav',always_2d=True)
assert rate==fs and len(voice)==len(clock)
timing=json.loads((ep/'timeline/voice.json').read_text(encoding='utf8'))
for at,duration,root,intervals,vol in [(0,4.91,36.71,[0,19,24,25],.91),(2.84,6.23,36.71,[0,12,19,26],.75),(6.65,6.17,48.999,[0,7,14,21,31],.56),(10.9,7.79,36.71,[0,12,19,25,38],.68),(16.23,6.12,32.70,[0,12,19,26,30],.88),(20.72,4.81,34.65,[0,11,18,24,31,37],.92),(27.94,6.7,36.71,[0,12,19,26,39],.53),(32.8,7.67,43.65,[0,12,16,19,26,36],.32),(38.75,7.36,32.7,[0,12,19,28,31],.30),(44.14,6.56,29.135,[0,12,19,26,33],.48),(48.84,5.58,36.71,[0,12,19,24,26],.54)]:
    t=np.arange(round(fs*duration))/fs
    a=round(at*fs)
    env=np.sin(np.minimum(1,t/(.08 if not at else 1.85))*np.pi/2)**2*np.sin(np.minimum(1,(duration-t)/(.25 if at==24 else 1.95))*np.pi/2)**2
    for i,n in enumerate(intervals):
        f=root*2**(n/12)
        for j in range(3):
            pan=rng.uniform(-.86,.86) if i>0 else .01
            phase=2*np.pi*f*(1+rng.uniform(-.004,.004))*t+rng.uniform(0,6)+.43*np.sin(2*np.pi*t*rng.uniform(.13,.36))
            wave=np.sin(phase)+.28*np.sin(2*phase+.4)+.11*np.sin(3*phase)+.057*np.sin(5*phase+.24)
            bow=1+.11*np.sin(2*np.pi*t*rng.uniform(.16,.39)+rng.uniform(0,6))
            music[a:a+len(t)]+=((vol*env*wave*bow)/(1+i*.78))[:,None]*np.sqrt([1-pan,1+pan])
for j in range(32):
    at=11.75+j*.411+(j%2)*.009
    if at>=24.83:break
    a=round(at*fs)
    t=np.arange(round(.377*fs))/fs
    for p,n in enumerate([50,57,62,65,62,57,50,61] if j%8 in (0,4) else [50,57,62+(j%4==3)]):
        hz=440*2**((n-(2 if j>=16 else 0)-69)/12)
        x=2*np.pi*hz*t+rng.random()*6.28+.054*np.sin(39*t)
        bow=np.sin(x)+.54*np.sin(x*2)+.29*np.sin(x*3.002)+.17*np.sin(x*4.008)+.07*np.sin(x*6.998)
        env=np.sin(np.pi*(t/.377)**.68)**1.55
        music[a:a+len(t)]+=(.33*env*bow*(.6+j*.023))[:,None]*rng.uniform(.64,1.1,(1,2))
for at,n,v in [(3.18,50,.63),(7.19,69,.73),(10.7,74,.61),(12.13,61,.39),(17.13,62,.36),(28.37,50,.82),(28.45,69,1.1),(29.61,65,.7),(30.38,64,.66),(31.19,57,.56),(32.6,62,.73),(33.39,53,.69),(33.46,60,.64),(34.8,69,.9),(35.6,72,.57),(36.39,76,1.1),(37.92,72,.77),(38.78,48,.65),(38.84,67,.88),(39.62,64,.69),(40.44,60,.61),(41.92,62,1.08),(42.8,64,.77),(43.57,69,.65),(44.87,46,.72),(44.95,65,.64),(46.56,64,.76),(47.37,62,.56),(48.91,57,.78),(49.82,50,.64),(49.95,65,.96),(51.3,64,.67),(52.8,62,.97)]:
    t=np.arange(min(round((60-at)*fs),round(5.01*fs)))/fs
    a=round(at*fs)
    for q,amp in [(1.,1),(2.003,.39),(3.017,.16),(4.042,.08),(5.07,.036)]:
        strike=np.sin(2*np.pi*440*2**((n-69)/12)*q*t+.013*np.sin(37*t))
        tone=v*amp*strike*(1-np.exp(-110*t))*np.exp(-(.62+.22*q)*t)*np.minimum(1,(t[-1]-t)/.4)
        music[a:a+len(t)]+=tone[:,None]*rng.uniform(.68,1.25,(1,2))
events=[]
for at in [.05,.79,1.31,1.99,2.42,2.97,12.28,13.09,13.76,14.55,15.17,15.86,16.5,17.11,17.67,18.23,18.82,19.36,19.94,20.43,20.96,21.47,22.0,22.5,23.07,23.61,24.2,24.79,25.39,26.04,26.69,27.36,28.09,28.87,29.65,30.47,31.28,32.14,33.02,33.93,34.86,35.79,36.74,37.69,38.64,39.59,40.54,41.49,42.44,43.39,44.34]:
    events.append(('heart',at,.395,float(np.interp(at,[.05,2.97,12.28,20,24.8,25.4,28.09,35,44.34],[.37,.28,.24,.33,.36,.43,.31,.12,.035])),.02))
for at in [.36,1.15,1.78,2.41,12.29,13.02,13.75,14.46,16.68,17.31,17.91,18.52,19.11,20.36,20.96,21.55,22.15,23.21,24.31,29.65,32.14,34.86,36.74,39.59,42.44]:
    events.append(('monitor',at,.134,.048 if at<25 else .023,-.46))
for at in [0,3.09,7.06,12,17.22,22.04,28.07,45.05,49.9,54.57]:
    events.append(('low',at,1.33,.58 if at in [0,54.57] else .285,0))
for at in [.47,1.46,2.43,12.04,12.6,13.9,14.46,14.95,16.17,17.07,18.3,20.94,22.17,24.26,28.3,29.33,30.49,31.52,32.14,33.78,34.23]:
    for j in range(6):
        events.append(('crack',at+rng.exponential(.086),rng.uniform(.21,.56),(.107 if 12<=at<18 else .047 if at<25 else .035)/(1+j*.39),rng.uniform(-.65,.55)))
    events.append(('grind',at,.59,.062 if at<25 else .035,.07))
for j in range(46):
    at=rng.uniform(28.23,34.65)
    events.append(('splinter',at,.47,rng.uniform(.006,.038),rng.uniform(-1,1)))
for at,d,v in [(0,3.21,.057),(3.1,4.03,.04),(7.01,4.96,.032),(11.99,13.06,.061),(28.1,10.94,.041),(37.74,7.3,.036),(45,9.52,.047)]:
    events.append(('air',at,d,v,-.16))
for at in [2.79,6.74,11.46,16.91,18.36,19.76,21.7,27.68,34.36,44.6,49.6,53.43]:
    events.append(('rush',at,.98,.075,.06))
for at in [1.98,12.6,16.55,18.19,21.36,23.97,36.96,43.41,47.92]:
    events.append(('breath',at,.76,.052,.05))
for at in [3.14,3.38,3.61,4.81,53.28,54.42,54.72,54.98]:
    events.append(('bolt',at,.99,.47 if at in [3.14,54.42,54.98] else .26,rng.uniform(-.46,.46)))
for at in [7.11,7.23,7.29,7.33,7.86,8.61,8.7,8.81,8.9,8.94,9.01,9.25,9.28,9.48,10.09,10.16,10.22,10.33,10.49,10.55,10.65,10.71,10.75,10.93,11.04,49.92,50.01]:
    events.append(('tablet',at,.12,rng.uniform(.062,.135),rng.uniform(-.55,.54)))
for at in [17.35,17.85,18.35,18.82,19.24,19.64,20.01,20.37,20.75,21.1,21.45,21.83]:
    events.append(('wheel',at,.35,.086,rng.uniform(-.73,.73)))
events.extend([('stone',3.47,1.44,.158,.03),('stone',53.00,1.45,.18,-.04),('machinery',3.1,3.96,.058,.14),('machinery',45.01,5.39,.084,-.13),('machinery',50.04,4.77,.061,.07),('air',17.34,4.75,.19,-.16),('drop',24.69,.37,.033,.16),('drop',24.78,.36,.028,.11),('drop',25.03,.36,.044,.04)])
for kind,at,d,vol,pan in events:
    a=round(at*fs)
    t=np.arange(round(d*fs))/fs
    noise=rng.standard_normal(len(t))
    fade=np.minimum(1,(d-t)/min(d*.07,.035))
    if kind in ['splinter','crack','drop']:
        f=rng.uniform(1120,3290) if kind=='splinter' else rng.uniform(510,2140)
        if kind=='drop':
            wave=np.sin(2*np.pi*f*(t+.66*t*t))*np.exp(-39*t)+.2*np.sin(2*np.pi*.42*f*t)*np.exp(-22*t)
        else:
            wave=np.zeros_like(t)
            for k in [1,1.483,2.135,3.382,4.517]:
                wave+=np.sin(2*np.pi*f*k*t)*np.exp(-t*k*(8.7 if kind=='splinter' else 17.6))/k
            wave+=signal.sosfilt(signal.butter(2,1670,'highpass',fs=fs,output='sos'),noise)*np.exp(-t*(460 if kind=='crack' else 209))*.81
            if kind=='crack':
                wave*=.125
                wave+=signal.sosfilt(signal.butter(2,[166,8470],fs=fs,output='sos',btype='bandpass'),noise)*np.exp(-t*134)*2.2
                wave+=.8*np.sin(2*np.pi*(135*t+.5*(1-np.exp(-135*t))))*np.exp(-t*61)
                for k in range(19):
                    delay=rng.exponential(.043)
                    length=rng.uniform(.003,.022)
                    first=round(delay*fs)
                    last=min(len(wave),first+round(fs*length))
                    if last>first:
                        v=t[:last-first]
                        freq=rng.uniform(1240,8630)
                        wave[first:last]+=(noise[first:last]*.6+np.sin(2*np.pi*freq*v))*np.exp(-v*5/length)*rng.uniform(.12,.61)
            else:
                wave*=.39
                wave+=noise*np.exp(-t*110)*.79
        wave*=1-np.exp(-t*5100)
    elif kind=='low':
        wave=(np.sin(2*np.pi*(45*t+3.66*(1-np.exp(-t*20))))+.34*np.sin(2*np.pi*84*t))*np.exp(-t*3.76)*(1-np.exp(-t*240))
    elif kind=='heart':
        wave=np.zeros_like(t)
        for when,hz,strength in [(0,66,1),(.139,79,.62)]:
            v=np.maximum(0,t-when)
            wave+=strength*(np.sin(2*np.pi*(hz*v-82*v*v))+.4*np.sin(2*np.pi*2*hz*v))*np.exp(-v*27)*(1-np.exp(-v*325))
    elif kind=='monitor':
        hz=932 if at<25 else 699
        wave=(np.sin(2*np.pi*hz*t)+.19*np.sin(4*np.pi*hz*t))*np.minimum(1,t*137)*np.minimum(1,(d-t)*31)
    elif kind=='bolt':
        wave=np.zeros_like(t)
        for k in (0,.051):
            v=np.maximum(0,t-k)
            for hz,a0,decay in [(58,.46,12),(132,.35,18),(247,.18,21),(452,.13,21),(1122,.031,23),(2421,.025,17)]:
                wave+=a0*np.sin(2*np.pi*hz*(v+.00038*(1-np.exp(-200*v))))*np.exp(-v*decay)
            wave+=noise*.64*np.exp(-87*v)*(t>=k)
            wave+=.71*np.sin(2*np.pi*(78*v+2*(1-np.exp(-49*v))))*np.exp(-v*13)
        wave+=signal.sosfilt(signal.butter(2,[90,2900],fs=fs,btype="bandpass",output="sos"),noise)*np.exp(-10*t)*.7
    elif kind=='tablet':
        hz=rng.uniform(789,1510)
        wave=(.85*np.sin(2*np.pi*hz*t)+.35*np.sin(2*np.pi*2.43*hz*t)+noise*.4)*np.exp(-132*t)
    elif kind=='wheel':
        wave=signal.sosfilt(signal.butter(2,[90,940],fs=fs,btype='bandpass',output='sos'),noise)
        wave+=np.sin(2*np.pi*(111*t-30*t*t))*np.exp(-36*t)+.13*np.sin(2*np.pi*723*t)*np.exp(-17*t)
    elif kind=='machinery':
        wave=(np.sin(2*np.pi*53*t)+.48*np.sin(2*np.pi*106.4*t)+.19*np.sin(2*np.pi*214*t))*np.sin(np.pi*t/d)**.54
    else:
        lo,hi={'air':(46,480),'breath':(330,1970),'grind':(420,4400),'rush':(73,960),'burst':(39,3500),'stone':(42,394)}[kind]
        wave=signal.sosfilt(signal.butter(3,[lo,hi],btype='bandpass',fs=fs,output='sos'),noise)
        wave/=max(np.std(wave),.0001)
        if kind=='burst':
            wave=wave*np.exp(-t*6.03)+np.sin(2*np.pi*(63*t-9*t*t))*np.exp(-t*3.35)+noise*.68*np.exp(-t*4.95)
        elif kind=='stone':
            friction=signal.sosfilt(signal.butter(2,[290,1900],fs=fs,output='sos',btype='bandpass'),noise)
            texture=.68+.10*np.sin(19*t+2*np.sin(8*t))+.14*np.sin(4*t+1.6*np.sin(2*t))
            wave=wave*texture+.37*np.sin(2*np.pi*(78*t+1.77*t*t))+.54*friction*texture+.018*noise
            for pos in [.07,.49,1.11,1.29]:
                v=np.maximum(0,t-pos)
                wave+=np.sin(2*np.pi*(105+35*pos)*v)*np.exp(-24*v)*1.45
            wave*=np.minimum(1,t*4)*np.minimum(1,(d-t)*14)
        elif kind=='grind':
            wave=(wave*.28+np.sin(2734*t+4*np.sin(71*t))*.17)*np.maximum(0,.3+.52*np.sin(56*t)+.42*np.sin(83*t))**2*np.sin(np.pi*t/d)
        elif kind=='breath':
            wave+=.56*signal.sosfilt(signal.butter(2,[170,660],btype='bandpass',fs=fs,output='sos'),noise)
            wave*=np.sin(np.pi*(t/d)**.65)**2*(1+.19*np.sin(113*t))
        elif kind=='rush':
            wave*=np.sin(np.pi*t/d)**4
        else:
            wave*=np.sin(np.pi*t/d)**.51
        wave*=.38
    fx[a:a+len(t)]+=(wave*fade*vol)[:,None]*np.sqrt([1-pan,1+pan])
for track,strength in [(fx,.29),(music,.23)]:
    for c in [0,1]:
        t=np.arange(round(fs*2.4))/fs
        impulse=rng.standard_normal(len(t))*np.exp(-t*2.87)*(1-np.exp(-np.maximum(0,t-.029)*48))
        impulse/=np.linalg.norm(impulse)
        track[:,c]+=signal.oaconvolve(track[:,c],impulse)[:len(clock)]*strength
    track*=np.minimum(1,(60-clock)/.61)[:,None]
music*=np.interp(clock,[0,2.91,5,12,17,21.89,24.36,25.04,28,29,32,35,39,45,50,53.78,54.42,60],[.95,.81,.8,.62,.74,.85,.92,0,0,.89,.97,1.09,1.16,.84,.79,.82,0,0])[:,None]
fx=.78*np.tanh(fx/.78)
level={}
for name,track,target in [('score',music,-28.0),('effects',fx,-27.4)]:
    m=subprocess.run([ff,'-hide_banner','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af','loudnorm=I=-24:TP=-2:LRA=11:print_format=json','-f','null','NUL'],input=track.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode('utf8')
    measured=float(json.loads(m[m.rfind('{'):m.rfind('}')+1])['input_i'])
    track*=10**((target-measured)/20)
    if name=='effects':
        track[:]=.58*np.tanh(track/.58)
    level[name]={'before':measured,'target_before_ducking':target}
    sf.write(out/(name+'.wav'),track,fs,subtype='PCM_24')
duck=np.ones(len(clock))
for item in timing['sentences']:
    a,b=item['start'],item['end']
    duck=np.minimum(duck,np.interp(clock,[a-.23,a,b,b+.37],[1,.794,.794,1]))
bed=(music+fx*duck[:,None])*duck[:,None]
safe=np.minimum(1.,np.maximum(0,.886-np.max(abs(voice),axis=1))/np.maximum(.00001,np.max(abs(bed),axis=1)))
from scipy.ndimage import minimum_filter1d,uniform_filter1d
gain=uniform_filter1d(minimum_filter1d(safe,size=4800),size=3900)
master=voice+bed*gain[:,None]
level.update(peak=float(abs(master).max()),minimum_bed_gain=float(gain.min()),voice_processing='Original normalized units, resampled from 24 to 48 kHz. No voice gain riding or time scaling.',music='Original score and procedural foley for SCP-500, 48 kHz stereo, seed 500.')
assert level['peak']<.99
sf.write(out/'master.wav',master,fs,subtype='PCM_24')
(out/'mix.json').write_text(json.dumps({'level':level,'effects':events},ensure_ascii=False,indent=2),encoding='utf8')
print("음성 배치와 배경음 출력을 마치는 단계 :: ",level)
