import json
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
import numpy as np

root=Path(__file__).resolve().parents[2]/"scp_document/scp_087"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"));f=imageio_ffmpeg.get_ffmpeg_exe()
rate=48000;duration=p["duration_seconds"];count=round(duration*rate)
rng=np.random.default_rng(10087);timeline=np.arange(count,dtype=np.float32)/rate
bed=.0032*np.sin(2*np.pi*38.89*timeline)+.0014*np.sin(2*np.pi*58.27*timeline)+.0008*np.sin(2*np.pi*116.54*timeline)
noise=rng.standard_normal(count).astype(np.float32)
bed+=np.convolve(noise,np.ones(79)/79,mode="same")*.002
events=[{"type":"low_stairwell_room_tone","start":0,"end":p["speech_end"]}]
for shot in p["shots"]:
    start,end=shot["start"],shot["end"];name,pose=shot["name"],shot["pose"]
    field=(name=="expedition_one" and pose in [2,3]) or (name=="first_return" and pose in [0,1]) or (name=="expedition_two" and pose==1) or (name=="expedition_three" and pose in [1,2]) or (name=="third_end" and pose in [0,1,2])
    if field:
        fast=(name=="first_return" and pose==1) or (name=="third_end" and pose==1)
        for i,step in enumerate(np.arange(start+.12,end-.35,.30 if fast else .61)):
            t=np.arange(round(.34*rate),dtype=np.float32)/rate
            foot=(np.sin(2*np.pi*93*t)*np.exp(-t*25)+rng.standard_normal(len(t))*.23*np.exp(-t*80))*.027
            a=round(float(step)*rate)
            bed[a:a+len(foot)]+=foot
            for delay,gain in [(.085,.32),(.18,.17),(.31,.08)]:
                b=a+round(delay*rate);n=min(len(foot),count-b);bed[b:b+n]+=foot[:n]*gain
        events.append({"type":"echoing_fast_steps" if fast else "echoing_concrete_steps","start":start,"end":end})
        length=end-start
        t=np.arange(round(length*rate),dtype=np.float32)/rate
        breath=rng.standard_normal(len(t)).astype(np.float32)
        breath=np.convolve(breath,np.ones(7)/7,mode="same")-np.convolve(breath,np.ones(53)/53,mode="same")
        envelope=np.maximum(0,np.sin(2*np.pi*(1.1 if fast else .7)*t))**2
        breath*=envelope*(.008 if fast else .0035)*np.minimum(1,t/.15)*np.minimum(1,(length-t)/.15)
        a=round(start*rate);bed[a:a+len(breath)]+=breath
    if name=="light_test" and pose==1:
        a,b=round(start*rate),round(end*rate);bed[a:b]+=.003*np.sin(2*np.pi*120*timeline[a:b])
    if name=="expedition_two" and pose==1:
        t=np.arange(round(.18*rate),dtype=np.float32)/rate
        press=(np.sin(2*np.pi*740*t)+rng.standard_normal(len(t))*.4)*np.exp(-t*90)*.008
        a=round((start+.5)*rate);bed[a:a+len(press)]+=press
        events.append({"type":"adhesive_LED_press","start":start+.5})
    if name=="third_end" and pose==3:
        t=np.arange(round(.16*rate),dtype=np.float32)/rate
        hiss=rng.standard_normal(len(t))*np.exp(-t*22)*.012
        a=round(start*rate);bed[a:a+len(hiss)]+=hiss
        events.append({"type":"video_radio_signal_cut","start":start})
silence=p["speech_end"]+1.66
bed[round(silence*rate):]=0
bed*=np.minimum(1,timeline/.3)
source=root/"audio/sound_design_source_01.wav"
stereo=np.column_stack([bed,bed+np.roll(bed,197)*.055])
with wave.open(str(source),"wb") as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes((np.clip(stereo,-.95,.95)*32767).astype(np.int16).tobytes())
normalized=root/".production/room_tone_normalized_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(source),"-af","highpass=f=28,lowpass=f=6500,loudnorm=I=-31:TP=-8:LRA=10","-ar",str(rate),"-ac","2",str(normalized)],check=True)
with wave.open(str(normalized),"rb") as inp:
    sound=np.frombuffer(inp.readframes(inp.getnframes()),dtype=np.int16).reshape(-1,2).astype(np.float32)/32768
child=np.zeros((count,2),dtype=np.float32)
raw=subprocess.run([f,"-v","error","-i",str(root/"audio/child_source_01.mp3"),"-af","highpass=f=290,lowpass=f=2300","-f","s16le","-ar",str(rate),"-ac","1","pipe:1"],stdout=subprocess.PIPE,check=True).stdout
voice=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768
voice/=max(.01,np.max(np.abs(voice)))
echo=np.zeros(len(voice)+round(1.1*rate),dtype=np.float32)
for delay,gain in [(0,.48),(.48,.26),(.93,.16)]:
    a=round(delay*rate);echo[a:a+len(voice)]+=voice*gain
for scene_id,offset,gain in [(4,.4,.07),(5,.4,.065),(6,2.5,.065),(7,5.8,.07),(7,13.8,.17)]:
    scene=next(s for s in p["scenes"] if s["id"]==scene_id)
    start=scene["start"]+offset
    cut=next(s["start"] for s in p["shots"] if s["name"]=="third_end" and s["pose"]==3) if scene_id==7 else scene["end"]
    a=round(start*rate);n=min(len(echo),round(cut*rate)-a)
    if n<=0:continue
    segment=echo[:n]*gain
    segment*=np.minimum(1,np.arange(n)/(.2*rate))*np.minimum(1,np.arange(n,0,-1)/(.15*rate))
    child[a:a+n,0]+=segment;child[a:a+n,1]+=np.roll(segment,307)*.92
    events.append({"type":"distant_child_pleading_reenactment","start":start,"gain":gain,"no_child_visual":True})
for start in [p["speech_end"]+.22,p["speech_end"]+.76,p["speech_end"]+1.30]:
    t=np.arange(round(.34*rate),dtype=np.float32)/rate
    knock=(np.sin(2*np.pi*179*t)*np.exp(-t*23)+.32*np.sin(2*np.pi*363*t)*np.exp(-t*30)+rng.standard_normal(len(t))*.18*np.exp(-t*95))*.14
    a=round(start*rate);sound[a:a+len(knock),0]+=knock;sound[a:a+len(knock),1]+=knock*.95
    events.append({"type":"final_door_knock","start":start})
sound[round(silence*rate):]=0;child[round(silence*rate):]=0
sound_path=root/"audio/sound_design_01.wav";child_path=root/"audio/child_distant_effect_01.wav"
for path,array in [(sound_path,sound),(child_path,child)]:
    with wave.open(str(path),"wb") as out:
        out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes((np.clip(array,-.95,.95)*32767).astype(np.int16).tobytes())
mix=root/"audio/mix_01.wav"
subprocess.run([f,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-i",str(sound_path),"-i",str(child_path),"-filter_complex","[0:a]asplit[voice][control];[1:a][control]sidechaincompress=threshold=0.014:ratio=4:attack=8:release=180[bed];[voice][bed][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.94:level=disabled[a]","-map","[a]","-t",str(duration),"-ar",str(rate),"-ac","2",str(mix)],check=True)
subprocess.run([f,"-y","-v","error","-i",str(mix),"-c:a","libmp3lame","-b:a","192k",str(root/"exports/audio_mix_01.mp3")],check=True)
events.append({"type":"total_silence_after_three_knocks","start":silence})
(root/".production/sound_events_01.json").write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP10 발걸음과 먼 울음·세 번의 노크 저장하는 단계 :: ",duration,flush=True)
