import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_004"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(425004)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.0045*np.sin(2*np.pi*36.708*timeline+.10*np.sin(timeline*.15))
bed+=.0018*np.sin(2*np.pi*55*timeline)
events=[]
for j,start in enumerate(np.arange(.3,duration-4,13.1)):
    length=min(14.5,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[65.406,61.735,73.416,58.270][j%4]
    phase=2*np.pi*hz*t+.10*np.sin(2*np.pi*4.7*t)
    chord=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,8):
        chord+=np.sin(phase*harmonic)/(harmonic**1.75)
    chord+=.22*np.sin(phase*1.4983)
    chord*=np.minimum(1,t/1.5)*np.minimum(1,(length-t)/1.7)*.0055
    idx=round(float(start)*rate);n=min(len(chord),count-idx)
    bed[idx:idx+n]+=chord[:n]
    events.append({"type":"original_low_orchestral_swell","start":round(float(start),3)})
for j,start in enumerate(np.arange(.42,161.5,1.)):
    t=np.arange(round(.055*rate),dtype=np.float32)/rate
    tick=(np.sin(2*np.pi*(1510 if j%2 else 1090)*t)+rng.standard_normal(len(t))*.26)*np.exp(-t*105)*.009
    idx=round(float(start)*rate);bed[idx:idx+len(tick)]+=tick
for shot in p["shots"]:
    start=shot["start"]
    end=shot["end"]
    if shot["scene"]==3 or shot["id"] in [5,9,18,19,40]:
        effect_start=max(0,start-.12)
        t=np.arange(round(1.1*rate),dtype=np.float32)/rate
        bell=np.zeros(len(t),dtype=np.float32)
        for k,partial in enumerate([1,2.756,5.404,8.933]):
            bell+=np.sin(2*np.pi*146.832*partial*t)*np.exp(-t*(2.5+k*.8))/(k+1)**1.5
        bell=bell[::-1].copy()*np.minimum(1,(1.1-t)/.05)*.012
        idx=round(effect_start*rate);bed[idx:idx+len(bell)]+=bell
        events.append({"type":"reverse_bell_dimension_transition","start":round(effect_start,3)})
    if shot["id"] in [2,10,35,36,38]:
        for step in np.arange(start+.13,min(end-.2,161),.41):
            t=np.arange(round(.12*rate),dtype=np.float32)/rate
            thump=(np.sin(2*np.pi*82*t)*np.exp(-t*45)+rng.standard_normal(len(t))*.13*np.exp(-t*70))*.017
            idx=round(float(step)*rate);bed[idx:idx+len(thump)]+=thump
    if shot["id"] in [4,8,27,28,42]:
        effect_start=start+.3
        t=np.arange(round(.8*rate),dtype=np.float32)/rate
        grit=rng.standard_normal(len(t)).astype(np.float32)
        grit=np.convolve(grit,np.ones(11)/11,mode="same")
        scrape=(grit*.018+np.sin(2*np.pi*(430*t+170*t*t))*.003)*np.sin(np.pi*t/.8)**2
        idx=round(effect_start*rate);bed[idx:idx+len(scrape)]+=scrape
        events.append({"type":"rusted_metal_friction","start":round(effect_start,3)})
    if shot["id"] in [5,9,17,41]:
        effect_start=start+.18
        t=np.arange(round(1.2*rate),dtype=np.float32)/rate
        creak=(np.sin(2*np.pi*(97*t+8*np.sin(t*2)))+np.sin(2*np.pi*181*t)*.23)*np.sin(np.pi*t/1.2)**2*.008
        idx=round(effect_start*rate);bed[idx:idx+len(creak)]+=creak
        events.append({"type":"old_wood_door_creak","start":round(effect_start,3)})
    if shot["id"] in [1,11,12,13,14,15,16,19,38,39]:
        length=min(end-start,duration-start-.2)
        t=np.arange(round(length*rate),dtype=np.float32)/rate
        noise=rng.standard_normal(len(t)).astype(np.float32)
        noise=np.convolve(noise,np.ones(79)/79,mode="same")
        noise*=np.minimum(1,t/.35)*np.minimum(1,(length-t)/.35)*.018
        idx=round(start*rate);bed[idx:idx+len(noise)]+=noise
blackout=next(s["start"] for s in p["shots"] if s["id"]==32)
a=round(blackout*rate);b=round(125*rate)
bed[a:b]*=.06
bed[a:b]+=.002*np.sin(2*np.pi*27*timeline[a:b])
caller=next(d for d in p["dialogue"] if d["id"]=="future_caller")
a=round(caller["start"]*rate);b=round(caller["end"]*rate)
static=rng.standard_normal(b-a).astype(np.float32)
bed[a:b]+=static*.0009
t=np.arange(round(.38*rate),dtype=np.float32)/rate
ring=(np.sin(2*np.pi*937*t)+.55*np.sin(2*np.pi*1481*t))*(.5+.5*np.sin(2*np.pi*19*t))*np.minimum(1,t/.015)*np.minimum(1,(.38-t)/.02)*.014
idx=round(125.05*rate);bed[idx:idx+len(ring)]+=ring
events.append({"type":"emergency_telephone_ring","start":125.05})
clock=next(s for s in p["shots"] if s["id"]==26)
for start in np.arange(clock["start"]+2.2,clock["end"]-.2,.17):
    t=np.arange(round(.04*rate),dtype=np.float32)/rate
    tick=np.sin(2*np.pi*1390*t)*np.exp(-t*110)*.006
    tick=tick[::-1].copy()
    idx=round(float(start)*rate);bed[idx:idx+len(tick)]+=tick
a=round(161.94*rate);b=round(164.0*rate)
bed[a:b]*=.015
bed*=np.minimum(1,timeline/.5)*np.minimum(1,(duration-timeline)/1.1)
stereo=np.column_stack([bed,bed+np.roll(bed,203)*.05])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes((np.clip(stereo,-.95,.95)*32767).astype(np.int16).tobytes())
normalized=root/".production/ambience_normalized_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=27,lowpass=f=6500,loudnorm=I=-31:TP=-8:LRA=11","-ar",str(rate),"-ac","2",str(normalized)],check=True)
with wave.open(str(normalized),"rb") as inp:
    sound=np.frombuffer(inp.readframes(inp.getnframes()),dtype=np.int16).reshape(-1,2).astype(np.float64)/32768
for start in [162.05,162.65,163.25]:
    t=np.arange(round(.5*rate),dtype=np.float32)/rate
    impulse=(np.sin(2*np.pi*179*t)*np.exp(-t*25)+.38*np.sin(2*np.pi*327*t)*np.exp(-t*33)+rng.standard_normal(len(t))*.17*np.exp(-t*95))*.15
    impulse*=np.minimum(1,t/.0018)
    idx=round(start*rate);sound[idx:idx+len(impulse),0]+=impulse;sound[idx:idx+len(impulse),1]+=impulse*.94
    events.append({"type":"three_wooden_knocks","start":start})
sound_path=root/"audio/sound_design_01.wav"
with wave.open(str(sound_path),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes((np.clip(sound,-.95,.95)*32767).astype(np.int16).tobytes())
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound_path),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=220[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("시공간 음향과 세 번의 노크 저장하는 단계 :: ",str(mix),flush=True)

