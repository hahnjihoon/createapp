import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_035"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(3504)
t=np.arange(count,dtype=np.float32)/rate
bed=.009*np.sin(2*np.pi*41*t+.14*np.sin(t*.18))+.003*np.sin(2*np.pi*61.7*t)
bed*=.7+.15*np.sin(t*.21)
events=[]
notes=[0,7,3,10,8,3,-1]
for cycle in np.arange(.8,duration-3,17.2):
    for j,note in enumerate(notes):
        start=cycle+j*.72
        if start>duration-2:continue
        local=np.arange(round(2.7*rate),dtype=np.float32)/rate
        hz=880*2**(note/12)
        bell=np.sin(2*np.pi*hz*local)*np.exp(-local*2.1)+.32*np.sin(2*np.pi*hz*2.76*local)*np.exp(-local*3.8)+.09*np.sin(2*np.pi*(hz*4.13+.8)*local)*np.exp(-local*5.5)
        bell*=np.minimum(1,local/.003)*.006
        idx=round(start*rate);available=min(len(bell),count-idx)
        bed[idx:idx+available]+=bell[:available]
    events.append({"type":"original_music_box","start":round(float(cycle),3)})
pos=.7
while pos<duration-1:
    local=np.arange(round(.45*rate),dtype=np.float32)/rate
    a=np.sin(2*np.pi*(58*local-15*local**2))*np.exp(-local*27)
    s=np.maximum(0,local-.15)
    a+=(local>.15)*.55*np.sin(2*np.pi*44*s)*np.exp(-s*33)
    a*=np.minimum(1,local/.006)*(.035 if pos<p["scenes"][5]["start"] else .05)
    idx=round(pos*rate);available=min(len(a),count-idx)
    bed[idx:idx+available]+=a[:available]
    pos+=1.12+rng.uniform(-.07,.10)
for entry in p["dialogue"]:
    if entry["type"] not in ["mask","mask_final"]:continue
    src=root/"audio"/(entry["id"]+"_01.wav")
    raw=subprocess.run([f,"-v","error","-i",str(src),"-af","highpass=f=650,lowpass=f=3000","-f","s16le","-ar",str(rate),"-ac","1","pipe:1"],capture_output=True,check=True).stdout
    voice=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768
    if not len(voice):continue
    voice/=max(.01,float(np.max(np.abs(voice))))
    for delay,gain in [(0,.0018),(.23,.001)]:
        start=p["scenes"][5]["start"]+1.2+(entry["start"]%8)+delay
        idx=round(start*rate);available=min(len(voice),count-idx)
        if available>0:bed[idx:idx+available]+=voice[:available]*gain
    events.append({"type":"indistinct_whisper","source":entry["id"]})
for shot in p["shots"]:
    if shot["id"] in [2,24]:
        start=shot["start"]+shot.get("change_at",.7)
        local=np.arange(round(.7*rate),dtype=np.float32)/rate
        glass=np.sin(2*np.pi*(1450*local+80*local**2))*np.exp(-local*8)*.007
        idx=round(start*rate);available=min(len(glass),count-idx)
        bed[idx:idx+available]+=glass[:available]
        events.append({"type":"porcelain_expression_shift","start":round(start,3)})
    if shot["id"] in [16,20]:
        start=shot["start"]+.1
        local=np.arange(round(.16*rate),dtype=np.float32)/rate
        pulse=rng.standard_normal(len(local))*np.exp(-local*35)*.025
        idx=round(start*rate);available=min(len(pulse),count-idx)
        bed[idx:idx+available]+=pulse[:available]
        if shot["id"]==16:
            local=np.arange(round(1.8*rate),dtype=np.float32)/rate
            alarm=np.sin(2*np.pi*(480*local+90*local**2))*np.sin(np.pi*local/1.8)**2*.005
            idx=round((start+.2)*rate);available=min(len(alarm),count-idx)
            bed[idx:idx+available]+=alarm[:available]
        events.append({"type":"recording_interruption","start":round(start,3)})
for start in [p["scenes"][5]["start"]+5,duration-3.5]:
    length=1.6
    local=np.arange(round(length*rate),dtype=np.float32)/rate
    env=np.maximum(0,np.sin(2*np.pi*5.7*local))**4*np.exp(-local*.7)*np.minimum(1,local/.06)
    laugh=(np.sin(2*np.pi*(214*local+7*np.sin(local*3)))+.42*np.sin(2*np.pi*421*local)+rng.standard_normal(len(local))*.15)*env*.010
    idx=round(start*rate);available=min(len(laugh),count-idx)
    bed[idx:idx+available]+=laugh[:available]
    events.append({"type":"uncanny_laughter_texture","start":round(start,3)})
bed*=np.minimum(1,t/.7)*np.minimum(1,(duration-t)/.8)
stereo=np.column_stack([bed,bed+np.roll(bed,251)*.04])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes((np.clip(stereo,-.9,.9)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6500,loudnorm=I=-30:TP=-6:LRA=11","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=260[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("오르골과 속삭임 음향 합치는 단계 :: ",str(mix),flush=True)

