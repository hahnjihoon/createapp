import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_076"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(8076)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.0028*np.sin(2*np.pi*36.708*timeline)+.0012*np.sin(2*np.pi*55*timeline)
events=[]
for j,start in enumerate(np.arange(.2,p["speech_end"]-1,9.4)):
    length=min(10.6,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[73.416,65.406,61.735,55][j%4]
    chord=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,8):chord+=np.sin(2*np.pi*hz*harmonic*t+.06*np.sin(2*np.pi*4.8*t))/(harmonic**1.8)
    chord+=.24*np.sin(2*np.pi*hz*1.498*t)
    chord*=np.minimum(1,t/1.2)*np.minimum(1,(length-t)/1.8)*.006
    a=round(float(start)*rate);n=min(len(chord),count-a);bed[a:a+n]+=chord[:n]
    events.append({"type":"original_low_cello_orchestral_bed","start":round(float(start),3)})
for scene in p["scenes"]:
    start,end=scene["start"],min(scene["end"],p["speech_end"])
    if scene["id"] in [1,2,3,4,5]:
        length=end-start
        t=np.arange(round(length*rate),dtype=np.float32)/rate
        wind=rng.standard_normal(len(t)).astype(np.float32)
        wind=np.convolve(wind,np.ones(101)/101,mode="same")*.016
        wind*=np.minimum(1,t/.15)*np.minimum(1,(length-t)/.3)
        a=round(start*rate);bed[a:a+len(wind)]+=wind
    if scene["id"] in [3,4,5]:
        for k,step in enumerate(np.arange(start+.17,end-.4,.76)):
            t=np.arange(round(.65*rate),dtype=np.float32)/rate
            drum=(np.sin(2*np.pi*(63*t-12*t*t))*np.exp(-t*8)+rng.standard_normal(len(t))*.06*np.exp(-t*30))
            drum*=.017 if k%4==0 else .008
            a=round(float(step)*rate);bed[a:a+len(drum)]+=drum
        events.append({"type":"war_drums","start":start,"end":end})
    if scene["id"] in [4,6,7,8]:
        for k,step in enumerate(np.arange(start+.25,end-.2,1.)):
            t=np.arange(round(.045*rate),dtype=np.float32)/rate
            tick=np.sin(2*np.pi*(1450 if k%2 else 1030)*t)*np.exp(-t*105)*.008
            a=round(float(step)*rate);bed[a:a+len(tick)]+=tick
        events.append({"type":"old_wristwatch_tick","start":start,"end":end})
    if scene["id"] in [2,4,6]:
        for j,step in enumerate(np.arange(start+.4,end-1,3.1)):
            t=np.arange(round(1.6*rate),dtype=np.float32)/rate
            hz=[220,261.625,195.998,164.813][j%4]
            pluck=(np.sin(2*np.pi*hz*t)+.22*np.sin(2*np.pi*hz*2*t)+.09*np.sin(2*np.pi*hz*3*t))*np.exp(-t*3.8)*.004
            a=round(float(step)*rate);bed[a:a+len(pluck)]+=pluck
        events.append({"type":"ancient_plucked_strings","start":start})
for shot in p["shots"]:
    start=shot["start"]
    if shot["name"] in ["coffin","awakening"]:
        t=np.arange(round(.7*rate),dtype=np.float32)/rate
        chain=(np.sin(2*np.pi*343*t)+.42*np.sin(2*np.pi*811*t)+rng.standard_normal(len(t))*.2)*np.exp(-t*5)*.009
        a=round((start+.15)*rate);bed[a:a+len(chain)]+=chain
        events.append({"type":"heavy_chain_stone","start":start+.15})
    if shot["name"]=="blade":
        t=np.arange(round(.55*rate),dtype=np.float32)/rate
        effect=(np.sin(2*np.pi*(280*t+120*t*t))*.008+rng.standard_normal(len(t))*.005)*np.sin(np.pi*t/.55)**2
        a=round((start+.5)*rate);bed[a:a+len(effect)]+=effect
        events.append({"type":"void_blade_draw","start":start+.5})
for d in p["dialogue"]:
    if d["type"]=="recording":
        a,b=round(d["start"]*rate),round(d["end"]*rate)
        bed[a:b]+=rng.standard_normal(b-a)*.0007
close=p["speech_end"]+.13
t=np.arange(round(.36*rate),dtype=np.float32)/rate
thud=(np.sin(2*np.pi*48*t)*np.exp(-t*13)+.35*np.sin(2*np.pi*114*t)*np.exp(-t*20)+rng.standard_normal(len(t))*.14*np.exp(-t*45))*.06
a=round(close*rate);bed[a:a+len(thud)]+=thud
silence=close+.38
bed[round(silence*rate):]=0
bed*=np.minimum(1,timeline/.22)
stereo=np.column_stack([bed,bed+np.roll(bed,173)*.045])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes((np.clip(stereo,-.95,.95)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=27,lowpass=f=6500,loudnorm=I=-31:TP=-8:LRA=10,volume=enable='gte(t,"+str(silence)+")':volume=0","-ar",str(rate),"-ac","2",str(sound)],check=True)
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=180[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"exports/audio_mix_01.mp3")],check=True)
events.append({"type":"coffin_close_then_total_silence","start":close,"silence_start":silence})
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP08 생생한 음향 저장하는 단계 :: ",duration,flush=True)
