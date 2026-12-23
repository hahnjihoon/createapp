import json, math, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_409'
out=ep/'audio'
source=out/'voice_01'
ff=str(base/'.tools/bin/ffmpeg.exe')
rng=np.random.default_rng(409)
fs=48000
clock=np.arange(fs*60)/fs
music=np.zeros((len(clock),2))
fx=np.zeros_like(music)
voice=np.zeros_like(music)
mixmeta=json.loads((source/'generation.json').read_text(encoding='utf8'))
speech,rate=sf.read(source/'narration_prepared.wav',always_2d=True)
offsets=[.12,12.55,30.36,47.65]
timing=json.loads((source/'timing.json').read_text(encoding='utf8'))
for unit,at in zip(mixmeta['unit_positions'],offsets):
    piece=speech[unit['first_sample']:unit['last_sample']]
    start=round(at*fs)
    voice[start:start+len(piece)*2]=signal.resample_poly(piece,2,1,axis=0)
    for sent in timing['sentences']:
        if sent['scene']!=unit['scene']:
            continue
        shift=at-unit['first_sample']/rate-timing['audio_timeline_offset_seconds']
        for key in ['start','end']:
            sent[key]+=shift
        for key in ['character_starts','character_ends']:
            sent[key]=[t+shift for t in sent[key]]
    unit['placed_at']=at
assert rate==24000 and len(speech)==mixmeta['unit_positions'][-1]['last_sample']
(ep/'timeline/voice.json').write_text(json.dumps({'sentences':timing['sentences'],'units':mixmeta['unit_positions'],'tempo':1.0,'original_units_seconds':sum(i['source_samples'] for i in mixmeta['unit_positions'])/rate},ensure_ascii=False,indent=2),encoding='utf8')
sf.write(out/'voice_timeline.wav',voice,fs,subtype='PCM_24')
for at,duration,root,intervals,vol in [(0,5.2,36.71,[0,12,19,25],.83),(3.2,10.4,41.20,[0,7,14,24,31],.48),(10.6,10,36.71,[0,12,19,25,38],.68),(17.2,8.9,32.70,[0,12,19,26,30],.88),(24,9.12,34.65,[0,11,18,24,31,37],.92),(35.7,10.5,36.71,[0,12,15,22,34],.71),(43.5,8.7,29.135,[0,12,19,26,33],.79),(49.4,10.25,36.71,[0,12,19,24,25],.69)]:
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
for at,n,v in [(1.2,74,.45),(4.44,69,1.0),(6.76,76,.51),(8.54,77,1.03),(11.2,73,.62),(13.32,62,.63),(16.86,69,.49),(19.57,65,.87),(22.32,64,.71),(24.67,63,.7),(26.17,69,.59),(27.26,77,.33),(36.82,77,.71),(38.15,76,.44),(41.97,69,.49),(45.5,65,.66),(48.14,62,.39),(51.3,61,.43),(55.09,50,1.02),(55.14,69,.62),(56.44,74,.46)]:
    t=np.arange(min(round((60-at)*fs),round(4.6*fs)))/fs
    a=round(at*fs)
    for q,amp in [(1.,1),(2.003,.39),(3.017,.16),(4.042,.08),(5.47,.036)]:
        strike=np.sin(2*np.pi*440*2**((n-69)/12)*q*t+.013*np.sin(37*t))
        tone=v*amp*strike*(1-np.exp(-110*t))*np.exp(-(.96+.29*q)*t)*np.minimum(1,(t[-1]-t)/.4)
        music[a:a+len(t)]+=tone[:,None]*rng.uniform(.68,1.25,(1,2))
events=[]
for at in [.015,1.11,2.28,2.97,3.42,8.65,12.22,13.72,15.27,16.4,18.07,19.44,20.05,21.75,22.69,23.92,24.65,26.03,27.38,28.57,29.26,29.63,30.18,31.47,32.53,32.87,33.08,37.86,38.17,39.56,41.31,42.28,43.83,46.23,48.98,54.97]:
    heavy=at in [.015,33.08,54.97]
    for j in range(26 if heavy else 6):
        events.append(('crack',at+(0 if not j else rng.exponential(.079)),rng.uniform(.14,.65),(.38 if heavy else .133)/(1+j*.49),rng.uniform(-.67,.67)))
for at in [.013,3.98,12,19.47,27.95,33.10,37.83,45,49.96,54.55,55.04]:
    events.append(('low',at,1.68,.64 if at in [.013,33.10,54.55] else .3,0))
for at in [4.1,5.12,7.46,8.28,10.59,11.66,13.44,16.47,17.98,19.2,28.04,44.52,47.09]:
    events.append(('drop',at,.49,.086,rng.uniform(-.8,.8)))
for at in [2.96,3.53,12.13,16.51,17.09,21.52,37.91,41.43,42.31]:
    events.append(('breath',at,rng.uniform(.38,.76),.049,rng.uniform(-.26,.26)))
for at in [12.24,13.12,13.94,14.8,15.55,16.38,17.07,17.72,18.32,19,19.62,20.26,21.04,21.79,22.52,23.3,24.14,25.05,26.1,27.39,38.08,38.84,39.46,40.16,40.96,41.71,42.56,43.49,44.32,45.13,46.17,47.28,48.5,49.84,51.37,53.05]:
    events.append(('heart',at,.37,(.153 if at<45 else .12*(54-at)/9),0))
for at,dur,amp in [(0,4,.048),(3.72,8.62,.059),(11.69,16.76,.027),(27.01,5.97,.048),(34.7,10.5,.043),(44.65,10.39,.037)]:
    events.append(('air',at,dur,amp,0))
for at in [3.63,7.96,11.54,19.14,27.62,32.39,33.04,33.41,37.57,44.62,49.57]:
    events.append(('rush',at,.93,.22 if at==33.04 else .085,rng.uniform(-.52,.52)))
for at in [.72,2.78,12.43,14.75,17.71,19.47,21.88,24.39,26.13,28.6,30.91,32.31,38.14,40.75,42.79]:
    events.append(('grind',at,rng.uniform(.63,2.05),.074,rng.uniform(-.38,.38)))
events.extend([('burst',33.098,1.73,.83,0),('ring',33.29,3.65,.035,.05),('stone',49.92,4.69,.164,.05),('machinery',45.04,9.68,.038,.1),('burst',54.57,.55,.32,0)])
for j in range(205):
    at=33.106+rng.exponential(.91)
    events.append(('splinter',at,rng.uniform(.09,.72),rng.uniform(.017,.105)*np.exp(-(at-33)*.32),rng.uniform(-1,1)))
for kind,at,d,vol,pan in events:
    if kind=='crack' and 8.42<=at<10:
        vol*=.025
    if kind=='crack' and 12.1<at<29.4:
        vol*=float(np.interp(at,[12.1,13.72,16.4,18.07,19.4,20,21.75,22.65,23.9,24.6,26.03,27.38,28.57,29.3],[.38,.65,1,.28,.46,.53,.69,.19,1,.4,.26,.74,.33,.76]))
    if kind=='crack' and 38.5<at<50:
        vol*=.4
    if kind=='heart':
        vol*=1.48
    if kind=='breath':
        vol*=1.31
    if kind=='grind':
        vol*=1.17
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
    elif kind=='ring':
        wave=np.sin(2*np.pi*(2820*t+11*np.sin(t)))*np.exp(-t*1.32)*(1-np.exp(-t*13))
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
            for pos in [.07,.49,1.11,1.29,1.78,2.38,3.22,3.68,4.08,4.39]:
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
music*=np.interp(clock,[0,2.3,4,8,11.9,18,22,28,32.9,33.4,37,40,45,49,54,55,60],[1,.78,1,.96,.92,1,.96,1.28,1.19,.16,.81,.83,1.06,.94,1,.65,.2])[:,None]
fx=.78*np.tanh(fx/.78)
level={}
for name,track,target in [('score',music,-28.0),('effects',fx,-26.8)]:
    m=subprocess.run([ff,'-hide_banner','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af','loudnorm=I=-24:TP=-2:LRA=11:print_format=json','-f','null','NUL'],input=track.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode('utf8')
    measured=float(json.loads(m[m.rfind('{'):m.rfind('}')+1])['input_i'])
    track*=10**((target-measured)/20)
    if name=='effects':
        track[:]=.58*np.tanh(track/.58)
    level[name]={'before':measured,'target_before_ducking':target}
    sf.write(out/(name+'.wav'),track,fs,subtype='PCM_24')
duck=np.ones(len(clock))
for a,b in [(.445,2.78),(4.15,7.32),(12.6,16.14),(17.68,21.1),(30.38,32.93),(38.09,41.15),(47.87,50.88)]:
    duck=np.minimum(duck,np.interp(clock,[a-.23,a,b,b+.37],[1,.794,.794,1]))
bed=(music+fx*duck[:,None])*duck[:,None]
safe=np.minimum(1.,np.maximum(0,.886-np.max(abs(voice),axis=1))/np.maximum(.00001,np.max(abs(bed),axis=1)))
from scipy.ndimage import minimum_filter1d,uniform_filter1d
gain=uniform_filter1d(minimum_filter1d(safe,size=4800),size=3900)
master=voice+bed*gain[:,None]
level.update(peak=float(abs(master).max()),minimum_bed_gain=float(gain.min()),voice_processing='Original normalized units, resampled from 24 to 48 kHz. No voice gain riding or time scaling.',music='Original score and procedural foley for SCP-409, 48 kHz stereo, seed 409.')
assert level['peak']<.99
sf.write(out/'master.wav',master,fs,subtype='PCM_24')
(out/'mix.json').write_text(json.dumps({'level':level,'effects':events},ensure_ascii=False,indent=2),encoding='utf8')
print("음성 배치와 배경음 출력을 마치는 단계 :: ",level)
