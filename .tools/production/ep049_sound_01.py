import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_049"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(4905)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.006*np.sin(2*np.pi*40*timeline+.13*np.sin(timeline*.19))
events=[]
for j,start in enumerate(np.arange(.3,duration-1,13.5)):
    length=min(14.5,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[65.406,73.416,61.735,77.782][j%4]
    phase=2*np.pi*hz*t+.15*np.sin(2*np.pi*5.1*t)
    bow=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,9):
        bow+=np.sin(phase*harmonic)/(harmonic**1.65)
    env=np.minimum(1,t/1.3)*np.minimum(1,(length-t)/1.5)
    bow*=env*(.007+.0015*np.sin(t*.7))
    idx=round(start*rate);available=min(len(bow),count-idx)
    bed[idx:idx+available]+=bow[:available]
    events.append({"type":"original_bowed_cello_like_drone","start":round(float(start),3)})
clock_stop=min(duration-2,next(d["end"] for d in p["dialogue"] if d["id"]=="healthy_people")+.10)
for j,start in enumerate(np.arange(.4,clock_stop,1.0)):
    t=np.arange(round(.065*rate),dtype=np.float32)/rate
    tick=(np.sin(2*np.pi*(1650 if j%2 else 1220)*t)+rng.standard_normal(len(t))*.45)*np.exp(-t*92)*.012
    idx=round(start*rate);bed[idx:idx+len(tick)]+=tick
events.append({"type":"clock_stops","start":round(clock_stop,3)})
pos=.8
while pos<duration-1:
    t=np.arange(round(.47*rate),dtype=np.float32)/rate
    t2=np.maximum(0,t-.16)
    pulse=(np.sin(2*np.pi*(59*t-16*t*t))*np.exp(-t*27)+(t>.16)*.55*np.sin(2*np.pi*46*t2)*np.exp(-t2*32))*np.minimum(1,t/.006)
    amp=.038 if pos<p["scenes"][5]["start"] else .048
    idx=round(pos*rate);available=min(len(pulse),count-idx)
    bed[idx:idx+available]+=pulse[:available]*amp
    pos+=1.10+rng.uniform(-.11,.10)
for shot in p["shots"]:
    if shot["id"] in [2,9,19,21]:
        start=shot["start"]+.25
        t=np.arange(round(.8*rate),dtype=np.float32)/rate
        clink=(np.sin(2*np.pi*1612*t)*np.exp(-t*10)+.45*np.sin(2*np.pi*2473*t)*np.exp(-t*15))*.011
        idx=round(start*rate);available=min(len(clink),count-idx)
        bed[idx:idx+available]+=clink[:available]
        events.append({"type":"metal_instrument_or_clasp","start":round(start,3)})
    if shot["id"] in [3,8]:
        start=shot["start"]+shot.get("change_at",.8)
        t=np.arange(round(.35*rate),dtype=np.float32)/rate
        low=np.sin(2*np.pi*(46*t-12*t*t))*np.exp(-t*11)*.045
        idx=round(start*rate);available=min(len(low),count-idx)
        bed[idx:idx+available]+=low[:available]
        events.append({"type":"contact_or_reanimation","start":round(start,3)})
t=np.arange(round(1.3*rate),dtype=np.float32)/rate
flat=np.sin(2*np.pi*740*t)*np.minimum(1,t/.03)*np.minimum(1,(1.3-t)/.1)*.004
idx=round((next(s["start"] for s in p["shots"] if s["id"]==8)+.25)*rate)
bed[idx:idx+len(flat)]+=flat
bed*=np.minimum(1,timeline/.6)*np.minimum(1,(duration-timeline)/.8)
stereo=np.column_stack([bed,bed+np.roll(bed,217)*.035])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes((np.clip(stereo,-.9,.9)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6000,loudnorm=I=-30:TP=-6:LRA=11","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=260[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("초침과 첼로풍 저음 합치는 단계 :: ",str(mix),flush=True)

