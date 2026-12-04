import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_079"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000;duration=p["duration_seconds"];count=round(duration*rate)
rng=np.random.default_rng(9079)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.003*np.sin(2*np.pi*36.708*timeline)+.0012*np.sin(2*np.pi*55*timeline)
noise=rng.standard_normal(count).astype(np.float32)
bed+=np.convolve(noise,np.ones(39)/39,mode="same")*.0023
bed+=np.sin(2*np.pi*120*timeline)*.0008
events=[{"type":"cassette_hiss_and_computer_fan","start":0,"end":p["speech_end"]}]
for j,start in enumerate(np.arange(.1,p["speech_end"]-1,8.7)):
    length=min(10.2,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[73.416,65.406,61.735,55][j%4]
    chord=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,7):chord+=np.sin(2*np.pi*hz*harmonic*t)/(harmonic**1.9)
    chord+=.2*np.sin(2*np.pi*hz*1.498*t)
    chord*=np.minimum(1,t/1.2)*np.minimum(1,(length-t)/1.4)*.005
    a=round(float(start)*rate);n=min(len(chord),count-a);bed[a:a+n]+=chord[:n]
    events.append({"type":"original_low_synth_bed","start":round(float(start),3)})
for start in np.arange(.65,p["speech_end"]-1,1.17):
    start=float(start+rng.uniform(-.16,.16))
    t=np.arange(round(.04*rate),dtype=np.float32)/rate
    click=(np.sin(2*np.pi*1240*t)+rng.standard_normal(len(t))*.2)*np.exp(-t*120)*.005
    a=round(start*rate);bed[a:a+len(click)]+=click
for shot in p["shots"]:
    start,end=shot["start"],shot["end"]
    name,pose=shot["name"],shot["pose"]
    if name=="garage" and pose==1:
        for step in np.arange(start+.15,end-.1,.115):
            t=np.arange(round(.035*rate),dtype=np.float32)/rate
            key=(rng.standard_normal(len(t))*.35+np.sin(2*np.pi*780*t))*np.exp(-t*160)*rng.uniform(.006,.011)
            a=round(float(step)*rate);bed[a:a+len(key)]+=key
        events.append({"type":"old_keyboard_typing","start":start,"end":end})
    if name=="transmission" and pose in [1,2]:
        for j,step in enumerate(np.arange(start+.2,end-.3,.72)):
            t=np.arange(round(.22*rate),dtype=np.float32)/rate
            hz=[620,920,1480,1120][j%4]
            beep=np.sin(2*np.pi*(hz*t+180*t*t))*np.minimum(1,t/.012)*np.minimum(1,(.22-t)/.025)*.006
            a=round(float(step)*rate);bed[a:a+len(beep)]+=beep
        events.append({"type":"analog_modem_data_pulses","start":start,"end":end})
    if name=="capture" and pose==2:
        t=np.arange(round((end-start)*rate),dtype=np.float32)/rate
        whirr=(np.sin(2*np.pi*185*t)*.002+np.sin(2*np.pi*370*t)*.0008)*np.minimum(1,t/.08)*np.minimum(1,(end-start-t)/.1)
        a=round(start*rate);bed[a:a+len(whirr)]+=whirr
        events.append({"type":"cassette_reel_motor","start":start})
    if name=="library" and pose==2:
        t=np.arange(round((end-start)*rate),dtype=np.float32)/rate
        paper=rng.standard_normal(len(t)).astype(np.float32)
        paper=(paper-np.convolve(paper,np.ones(29)/29,mode="same"))*.002
        paper*=np.minimum(1,t/.25)*np.minimum(1,(end-start-t)/.2)
        a=round(start*rate);bed[a:a+len(paper)]+=paper
        events.append({"type":"memory_fragment_paper_rustle","start":start})
    if name=="archive" and pose in [1,3]:
        t=np.arange(round(.55*rate),dtype=np.float32)/rate
        rustle=rng.standard_normal(len(t)).astype(np.float32)
        rustle=np.convolve(rustle,np.ones(5)/5,mode="same")*.005*np.sin(np.pi*t/.55)**2
        a=round((start+.2)*rate);bed[a:a+len(rustle)]+=rustle
    if name=="disposal" and pose==2:
        for step in np.arange(start+.1,end-.15,.21):
            t=np.arange(round(.08*rate),dtype=np.float32)/rate
            crackle=rng.standard_normal(len(t))*np.exp(-t*90)*rng.uniform(.004,.011)
            a=round(float(step)*rate);bed[a:a+len(crackle)]+=crackle
        events.append({"type":"paper_incineration_crackle","start":start,"end":end})
for d in p["dialogue"]:
    if d["type"]=="machine":
        t=np.arange(round(.065*rate),dtype=np.float32)/rate
        beep=np.sin(2*np.pi*880*t)*np.minimum(1,t/.005)*np.minimum(1,(.065-t)/.01)*.007
        a=round((d["start"]-.06)*rate);bed[a:a+len(beep)]+=beep
        events.append({"type":"crt_text_acknowledgment","start":d["start"]-.06})
shutdown=p["speech_end"]+.06
t=np.arange(round(.16*rate),dtype=np.float32)/rate
off=(np.sin(2*np.pi*(700*t-1400*t*t))*np.exp(-t*25)+rng.standard_normal(len(t))*.13*np.exp(-t*90))*.012
a=round(shutdown*rate);bed[a:a+len(off)]+=off
silence=shutdown+.18
bed[round(silence*rate):]=0
bed*=np.minimum(1,timeline/.22)
stereo=np.column_stack([bed,bed+np.roll(bed,187)*.04])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes((np.clip(stereo,-.95,.95)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=27,lowpass=f=6200,loudnorm=I=-31:TP=-8:LRA=10,volume=enable='gte(t,"+str(silence)+")':volume=0","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=180[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"exports/audio_mix_01.mp3")],check=True)
events.append({"type":"final_X_then_silence","start":shutdown,"silence_start":silence})
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP09 아날로그 컴퓨터 음향 저장하는 단계 :: ",duration,flush=True)
