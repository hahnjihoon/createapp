import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_003"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(3007)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.005*np.sin(2*np.pi*37*timeline+.12*np.sin(timeline*.21))
bed+=.0017*np.sin(2*np.pi*74*timeline)*(1+.25*np.sin(timeline*1.1))
events=[]
for j,start in enumerate(np.arange(.4,duration-2,12.7)):
    length=min(13.5,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[65.406,61.735,73.416,58.270][j%4]
    phase=2*np.pi*hz*t+.12*np.sin(2*np.pi*4.8*t)
    chord=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,8):
        chord+=np.sin(phase*harmonic)/(harmonic**1.7)
    chord+=.32*np.sin(phase*1.4983)
    envelope=np.minimum(1,t/1.6)*np.minimum(1,(length-t)/1.8)
    chord*=envelope*.006
    idx=round(float(start)*rate)
    bed[idx:idx+len(chord)]+=chord
    events.append({"type":"original_low_orchestral_drone","start":round(float(start),3)})
pos=1.1
while pos<duration-3:
    t=np.arange(round(.44*rate),dtype=np.float32)/rate
    second=np.maximum(0,t-.14)
    pulse=np.sin(2*np.pi*(58*t-12*t*t))*np.exp(-t*27)+(t>.14)*.55*np.sin(2*np.pi*44*second)*np.exp(-second*31)
    idx=round(pos*rate);n=min(len(pulse),count-idx)
    bed[idx:idx+n]+=pulse[:n]*.023
    pos+=1.16+rng.uniform(-.16,.14)
for shot in p["shots"]:
    if shot["id"] in [8,10,13,21,22]:
        start=shot["start"]+.16
        t=np.arange(round(.25*rate),dtype=np.float32)/rate
        hz=1046.5 if shot["id"] in [21,22] else 783.99
        beep=np.sin(2*np.pi*hz*t)*np.minimum(1,t/.01)*np.exp(-t*17)*.009
        idx=round(start*rate);bed[idx:idx+len(beep)]+=beep
        events.append({"type":"electronic_status_signal","start":round(start,3)})
    if shot["id"] in [9,14,15,22]:
        start=shot["start"]+.15
        t=np.arange(round(1.8*rate),dtype=np.float32)/rate
        texture=rng.standard_normal(len(t)).astype(np.float32)
        texture=np.convolve(texture,np.ones(23)/23,mode="same")
        hum=(np.sin(2*np.pi*(76*t-8*t*t))*.008+texture*.012)*np.sin(np.pi*t/1.8)**2
        idx=round(start*rate);bed[idx:idx+len(hum)]+=hum
        events.append({"type":"mechanical_tissue_reconstruction","start":round(start,3)})
paradise=next(s for s in p["shots"] if s["id"]==17)
reveal=next(s for s in p["shots"] if s["id"]==18)
for j,start in enumerate(np.arange(paradise["start"]+.45,reveal["start"]+.2,1.65)):
    t=np.arange(round(.32*rate),dtype=np.float32)/rate
    chirp=np.sin(2*np.pi*(1450*t+850*t*t))*np.sin(np.pi*t/.32)**2*.0028
    idx=round(float(start)*rate);bed[idx:idx+len(chirp)]+=chirp
    events.append({"type":"synthetic_false_birdsong","start":round(float(start),3)})
start=reveal["start"]+reveal.get("change_at",.8)
t=np.arange(round(.18*rate),dtype=np.float32)/rate
tear=rng.standard_normal(len(t))*np.exp(-t*32)*.012
idx=round(start*rate);bed[idx:idx+len(tear)]+=tear
events.append({"type":"projection_disruption","start":round(start,3)})
bed*=np.minimum(1,timeline/.6)*np.minimum(1,(duration-timeline)/.8)
stereo=np.column_stack([bed,bed+np.roll(bed,211)*.045])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as output:
    output.setnchannels(2);output.setsampwidth(2);output.setframerate(rate)
    output.writeframes((np.clip(stereo,-.9,.9)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6500,loudnorm=I=-30:TP=-6:LRA=11","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=260[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("생체 기계 음향 저장하는 단계 :: ",str(mix),flush=True)

