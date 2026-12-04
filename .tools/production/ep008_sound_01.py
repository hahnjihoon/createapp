import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / "scp_document/scp_008"
project = json.loads((root/"project_01.json").read_text(encoding="utf-8"))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
rate = 48000
duration = project["duration_seconds"]
count = round(duration*rate)
rng = np.random.default_rng(803008)
timeline = np.arange(count,dtype=np.float32)/rate
bed = .012*np.sin(2*np.pi*39*timeline+.15*np.sin(.21*timeline))+.005*np.sin(2*np.pi*58.2*timeline)+.0025*np.sin(2*np.pi*87*timeline+np.sin(.08*timeline))
bed *= .65+.20*np.sin(.18*timeline)+.10*np.sin(.39*timeline)
noise_len = rate*3
freq = np.fft.rfftfreq(noise_len,1/rate)
spectrum = np.fft.rfft(rng.standard_normal(noise_len))
spectrum *= ((freq>430)&(freq<3800))/np.sqrt(np.maximum(430,freq))
radio_noise = np.fft.irfft(spectrum).astype(np.float32)
radio_noise /= max(.001,np.std(radio_noise))
noise = np.tile(radio_noise,math.ceil(count/noise_len))[:count]
noise_env = np.full(count,.00065,dtype=np.float32)
events=[]
for d in project["dialogue"]:
    first=max(0,round((d["start"]-.18)*rate));last=min(count,round((d["end"]+.25)*rate))
    if d["id"]=="radio":
        noise_env[first:last]+=.008
        events.append({"type":"radio_static","start":d["start"],"end":d["end"]})
bed += noise*noise_env

heart_times=[]
pos=.65
incident=project["scenes"][3]["start"]
reactivation=project["scenes"][4]["start"]
while pos<duration-.8:
    tension=.15 if pos<incident else .65 if pos<reactivation else .9 if pos<project["scenes"][5]["start"] else .4
    local=np.arange(round(.48*rate),dtype=np.float32)/rate
    pulse=np.sin(2*np.pi*(62*local-19*local**2))*np.exp(-local*28)
    local2=np.maximum(0,local-.155)
    pulse+=(local>=.155)*.58*np.sin(2*np.pi*46*local2)*np.exp(-local2*33)
    pulse*=np.minimum(1,local/.007)
    amp=.045+.025*tension
    if incident+1<pos<reactivation and any(d["start"]-.3<pos<d["end"]+.2 for d in project["dialogue"]):
        amp*=.55
    index=round(pos*rate);available=min(len(pulse),count-index)
    bed[index:index+available]+=pulse[:available]*amp
    heart_times.append(round(pos,4))
    pos+=max(.64,1.17-.31*tension+rng.uniform(-.07,.12))

for scene_id,local_start,length,gain in [(1,.15,3.0,.008),(4,.1,4.1,.012),(5,.15,3.4,.011),(7,.15,4.8,.008)]:
    start=project["scenes"][scene_id-1]["start"]+local_start
    local=np.arange(round(length*rate),dtype=np.float32)/rate
    phase=2*np.pi*(410*local+(82/(2*np.pi*.52))*(1-np.cos(2*np.pi*.52*local)))
    siren=(np.sin(phase)+.22*np.sin(phase*2))
    siren*=np.minimum(1,local/.4)*np.minimum(1,(length-local)/.7)*gain
    index=round(start*rate);available=min(len(siren),count-index)
    bed[index:index+available]+=siren[:available]
    events.append({"type":"distant_warning_siren","start":round(start,3)})

for shot in project["shots"]:
    if shot["id"] in [14,23]:
        start=shot["start"]+.18
        local=np.arange(round(.62*rate),dtype=np.float32)/rate
        clank=(np.sin(2*np.pi*105*local)+.33*np.sin(2*np.pi*273*local))*np.exp(-local*11)
        clank+=rng.standard_normal(len(local))*np.exp(-local*46)*.35
        index=round(start*rate);available=min(len(clank),count-index)
        bed[index:index+available]+=clank[:available]*.045
        events.append({"type":"pressure_lock","start":round(start,3)})
    if shot["id"] in [12,16,17]:
        start=shot["start"]+.06
        local=np.arange(round(.09*rate),dtype=np.float32)/rate
        glitch=rng.standard_normal(len(local))*np.exp(-local*45)*.018
        index=round(start*rate);available=min(len(glitch),count-index)
        bed[index:index+available]+=glitch[:available]
        events.append({"type":"surveillance_break","start":round(start,3)})
    if shot["id"]==16:
        start=shot["start"]+.3
        local=np.arange(round(min(1.8,shot["end"]-start)*rate),dtype=np.float32)/rate
        tone=np.sin(2*np.pi*760*local)*.007
        tone*=np.minimum(1,local/.04)*np.minimum(1,(len(local)/rate-local)/.08)
        index=round(start*rate);available=min(len(tone),count-index)
        bed[index:index+available]+=tone[:available]
        events.append({"type":"flatline_monitor","start":round(start,3)})
    if shot["id"] in [4,21]:
        start=shot["start"]+.1
        local=np.arange(round(1.1*rate),dtype=np.float32)/rate
        air=rng.standard_normal(len(local))*np.sin(np.pi*local/1.1)**2*.003
        index=round(start*rate);available=min(len(air),count-index)
        bed[index:index+available]+=air[:available]
        events.append({"type":"cold_cabinet_air","start":round(start,3)})

bed*=np.minimum(1,timeline/.7)*np.minimum(1,(duration-timeline)/1.2)
left=bed+noise*noise_env*.12
right=bed+np.roll(noise,287)*noise_env*.12
stereo=np.column_stack([left,right])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes((np.clip(stereo,-.9,.9)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([ffmpeg,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=5000,loudnorm=I=-30:TP=-6:LRA=10","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([ffmpeg,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=260[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([ffmpeg,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps({"heartbeats":heart_times,"effects":events},ensure_ascii=False,indent=2),encoding="utf-8")
print("경고음과 낮은 배경음 합치는 단계 :: ",str(mix),flush=True)

