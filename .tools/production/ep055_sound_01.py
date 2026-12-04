import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_055"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000
duration=p["duration_seconds"]
count=round(duration*rate)
rng=np.random.default_rng(5506)
timeline=np.arange(count,dtype=np.float32)/rate
bed=.006*np.sin(2*np.pi*39*timeline+.11*np.sin(timeline*.17))+.002*np.sin(2*np.pi*57*timeline)
events=[]
for j,start in enumerate(np.arange(2.1,duration-3,10.7)):
    length=min(3.7,duration-start)
    t=np.arange(round(length*rate),dtype=np.float32)/rate
    hz=[130.813,155.563,123.471,146.832,103.826][j%5]
    note=np.zeros(len(t),dtype=np.float32)
    for harmonic in range(1,9):
        note+=np.sin(2*np.pi*hz*harmonic*t+harmonic*.021*t*t)/(harmonic**1.8)*np.exp(-t*(1.05+harmonic*.19))
    note=note[::-1].copy()
    note*=np.minimum(1,(length-t)/.10)*np.minimum(1,t/.12)*.013
    idx=round(float(start)*rate)
    bed[idx:idx+len(note)]+=note
    events.append({"type":"original_reverse_piano","start":round(float(start),3)})
breaks=[]
for shot in p["shots"]:
    if shot.get("memory_repeat"):
        point=shot["start"]+(shot["end"]-shot["start"])*.56
        events.append({"type":"six_frame_visual_repeat","start":round(point,3),"duration":.2})
        t=np.arange(round(.16*rate),dtype=np.float32)/rate
        snap=rng.standard_normal(len(t))*np.exp(-t*74)*.021
        idx=round(point*rate)
        bed[idx:idx+len(snap)]+=snap
for scene in p["scenes"][:-1]:
    timing=json.loads((root/".production/narration_timing_01.json").read_text(encoding="utf-8"))
    end=next(x["speech_end"] for x in timing if x["scene"]==scene["id"])
    breaks.append((end+.12,.16))
video_end=next(d["end"] for d in p["dialogue"] if d["id"]=="video_forgot")
breaks.append((video_end+.03,.10))
for j,start in enumerate(np.arange(.38,duration-3,1.)):
    if any(a-.4<start<a+.5 for a,b in breaks):
        continue
    t=np.arange(round(.055*rate),dtype=np.float32)/rate
    tick=(np.sin(2*np.pi*(1730 if j%2 else 1270)*t)+rng.standard_normal(len(t))*.25)*np.exp(-t*105)*.010
    idx=round(float(start)*rate)
    bed[idx:idx+len(tick)]+=tick
bed*=np.minimum(1,timeline/.6)*np.minimum(1,(duration-timeline)/.8)
stereo=np.column_stack([bed,bed+np.roll(bed,211)*.045])
source=root/"audio/sound_design_source_01.wav"
with wave.open(str(source),"wb") as output:
    output.setnchannels(2);output.setsampwidth(2);output.setframerate(rate)
    output.writeframes((np.clip(stereo,-.9,.9)*32767).astype(np.int16).tobytes())
sound=root/"audio/sound_design_01.wav"
subprocess.run([ffmpeg,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6500,loudnorm=I=-30:TP=-6:LRA=11","-ar",str(rate),"-ac","2",str(sound)],check=True)
premix=root/".production/premix_01.wav"
subprocess.run([ffmpeg,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=5:attack=8:release=260[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(premix)],check=True)
with wave.open(str(premix),"rb") as source:
    mixed=np.frombuffer(source.readframes(source.getnframes()),dtype=np.int16).reshape(-1,2).astype(np.float64)/32768
for start,length in breaks:
    idx=round(start*rate);size=round(length*rate);fade=round(.006*rate)
    envelope=np.zeros(size)
    envelope[:fade]=np.linspace(1,0,fade)
    envelope[-fade:]=np.linspace(0,1,fade)
    mixed[idx:idx+size]*=envelope[:,None]
    events.append({"type":"complete_silence_between_utterances","start":round(start,3),"duration":length})
mix=root/"audio/mix_01.wav"
with wave.open(str(mix),"wb") as output:
    output.setnchannels(2);output.setsampwidth(2);output.setframerate(rate)
    output.writeframes((np.clip(mixed,-1,1)*32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"audio/mix_01.mp3")],check=True)
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("기억 단절 음향 저장하는 단계 :: ",str(mix),flush=True)

