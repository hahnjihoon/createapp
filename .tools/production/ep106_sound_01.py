import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_106"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"));f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000;duration=p["duration_seconds"];count=round(duration*rate);rng=np.random.default_rng(12106)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.003*np.sin(2*np.pi*38.89*timeline)+.0013*np.sin(2*np.pi*58.27*timeline)
noise=rng.standard_normal(count).astype(np.float32);bed+=np.convolve(noise,np.ones(101)/101,mode="same")*.002
events=[{"type":"low_frequency_documentary_bed","start":0,"end":p["speech_end"]}]
for j,start in enumerate(np.arange(.2,p["speech_end"]-2,9.1)):
    length=min(10.4,duration-start);t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[58.27,65.406,55,61.735][j%4];chord=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,7):chord+=np.sin(2*np.pi*hz*harmonic*t)/(harmonic**1.9)
    chord+=.19*np.sin(2*np.pi*hz*1.498*t);chord*=np.minimum(1,t/1.5)*np.minimum(1,(length-t)/1.8)*.005
    a=round(float(start)*rate);n=min(len(chord),count-a);bed[a:a+n]+=chord[:n]
for shot in p["shots"]:
    start,end=shot["start"],shot["end"];name,pose=shot["name"],shot["pose"]
    if name in ["emergence","phasing"] or (name=="ending" and pose in [2,3]):
        t=np.arange(round(.8*rate),dtype=np.float32)/rate
        wet=(np.sin(2*np.pi*(160*t-65*t*t))*.006+np.convolve(rng.standard_normal(len(t)),np.ones(19)/19,mode="same")*.008)*np.sin(np.pi*t/.8)**2
        a=round((start+.15)*rate);bed[a:a+len(wet)]+=wet
        events.append({"type":"viscous_surface_passage","start":start+.15})
    if name=="corrosion_materials" and pose in [1,2,3]:
        for step in np.arange(start+.18,end-.2,.55):
            t=np.arange(round(.12*rate),dtype=np.float32)/rate
            crack=(rng.standard_normal(len(t))*.28+np.sin(2*np.pi*(340 if pose==1 else 170)*t))*np.exp(-t*65)*.008
            a=round(float(step)*rate);bed[a:a+len(crack)]+=crack
        events.append({"type":"material_corrosion_detail","start":start,"end":end})
    if name=="pocket_dimension":
        length=end-start;t=np.arange(round(length*rate),dtype=np.float32)/rate
        hiss=np.convolve(rng.standard_normal(len(t)),np.ones(5)/5,mode="same")*.0015
        hiss*=np.minimum(1,t/.15)*np.minimum(1,(length-t)/.15)
        a=round(start*rate);bed[a:a+len(hiss)]+=hiss
        if pose==3:
            t=np.arange(round(.18*rate),dtype=np.float32)/rate
            pulse=np.sin(2*np.pi*550*t)*np.sin(np.pi*t/.18)**2*.005
            a=round((start+.25)*rate);bed[a:a+len(pulse)]+=pulse
        events.append({"type":"degraded_observation_signal","start":start,"end":end})
    if name in ["containment_hero","containment_aux"]:
        a,b=round(start*rate),round(end*rate);bed[a:b]+=.0016*np.sin(2*np.pi*120*timeline[a:b])
        if pose==2:
            t=np.arange(round(.09*rate),dtype=np.float32)/rate
            click=np.sin(2*np.pi*780*t)*np.exp(-t*42)*.004
            a=round((start+.2)*rate);bed[a:a+len(click)]+=click
silence=p["speech_end"]+.16
fade=np.clip((silence-timeline)/.8,0,1);bed*=fade*np.minimum(1,timeline/.35);bed[timeline>=silence]=0
stereo=np.column_stack([bed,bed+np.roll(bed,173)*.045]);source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes((np.clip(stereo,-.95,.95)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6000,loudnorm=I=-32:TP=-8:LRA=9,volume=enable='gte(t,"+str(silence)+")':volume=0","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=4:attack=8:release=170[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"exports/audio_mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP12 분석 다큐멘터리 음향 저장하는 단계 :: ",duration,flush=True)
