tempo=project["voice"]["minimum_tempo_fit"]
captions=[]
details=[]
scene_audio=[]
cursor=.12
script=[project["title"],project["subtitle"],project["tagline"],""]
for source in sources:
    scene=source["scene"]
    number=str(scene["id"]).zfill(2)
    scene["start"]=round((cursor-.12)*30)/30
    effects="atempo="+str(tempo)+",highpass=f=65,lowpass=f=10500,equalizer=f=145:t=q:w=0.8:g=1.5,equalizer=f=310:t=q:w=1:g=-0.7,loudnorm=I=-17.5:TP=-2:LRA=7"
    raw=subprocess.run([ffmpeg,"-v","error","-f","s16le","-ar",str(sample_rate),"-ac","1","-i","pipe:0","-af",effects,"-f","s16le","-ar",str(sample_rate),"-ac","1","pipe:1"],input=(source["audio"]*32767).astype(np.int16).tobytes(),stdout=subprocess.PIPE,check=True).stdout
    audio=np.frombuffer(raw,dtype=np.int16).astype(np.float64)/32768
    pieces=[]
    script.extend(["SCENE "+number+". "+scene["title"]])
    local=0.
    for i in range(len(source["records"])+1):
        for d in dialogues:
            entry=d["entry"]
            if entry["scene"]==scene["id"] and entry["after_line"]==i:
                pieces.extend([np.zeros(round(.06*sample_rate)),d["audio"],np.zeros(round(.10*sample_rate))])
                entry["start"]=round(cursor+local+.06,3)
                entry["end"]=round(entry["start"]+len(d["audio"])/sample_rate,3)
                captions.append({"scene":scene["id"],"line":0,"start":entry["start"],"end":entry["end"],"text":entry["caption_prefix"]+entry["text"],"type":entry["type"]})
                script.append(entry["caption_prefix"]+entry["text"])
                local+=len(d["audio"])/sample_rate+.16
        if i==len(source["records"]):break
        record=source["records"][i]
        previous=source["records"][i-1] if i else None
        following=source["records"][i+1] if i+1<len(source["records"]) else None
        a=round(((previous["end"]+record["start"])/2/tempo)*sample_rate) if previous else 0
        b=round(((record["end"]+following["start"])/2/tempo)*sample_rate) if following else len(audio)
        chunk=audio[max(0,a):min(len(audio),b)]
        live=np.flatnonzero(np.abs(chunk)>.0035)
        if len(live):chunk=chunk[max(0,live[0]-1920):min(len(chunk),live[-1]+3360)]
        begin=cursor+local
        end=begin+len(chunk)/sample_rate
        captions.append({"scene":scene["id"],"line":i+1,"start":round(begin,3),"end":round(end,3),"text":record["text"],"type":"narration"})
        pieces.extend([chunk,np.zeros(round(.042*sample_rate))])
        script.append(record["text"])
        local+=len(chunk)/sample_rate+.042
    voice=np.concatenate(pieces)
    scene_audio.append((cursor,voice))
    with wave.open(str(root/"audio"/("scene_"+number+"_01.wav")),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(sample_rate);out.writeframes((voice*32767).astype(np.int16).tobytes())
    details.append({"scene":scene["id"],"speech_start":round(cursor,3),"speech_end":round(cursor+local,3),"tempo_fit":tempo,"extra_sentence_pause":.042})
    cursor+=local+.14
    print("공백 정리한 장면 음성 저장하는 단계 :: ",number,details[-1]["speech_start"],details[-1]["speech_end"],flush=True)
duration=round((cursor+2.65)*30)/30
if duration>180:raise RuntimeError("3분 이내 대본 압축 필요: "+str(duration))
project["duration_seconds"]=duration
project["speech_end"]=details[-1]["speech_end"]
for i,scene in enumerate(project["scenes"]):scene["end"]=project["scenes"][i+1]["start"] if i+1<len(project["scenes"]) else duration
full=np.zeros(round(duration*sample_rate),dtype=np.float64)
for start,voice in scene_audio:
    a=round(start*sample_rate);full[a:a+len(voice)]+=voice
with wave.open(str(root/"audio/narration_01.wav"),"wb") as out:
    out.setnchannels(1);out.setsampwidth(2);out.setframerate(sample_rate);out.writeframes((np.clip(full,-1,1)*32767).astype(np.int16).tobytes())
subprocess.run([ffmpeg,"-y","-v","error","-i",str(root/"audio/narration_01.wav"),"-c:a","libmp3lame","-b:a","192k",str(root/"exports/narration_01.mp3")],check=True)
captions.sort(key=lambda x:x["start"])
(root/"narration_script_01.txt").write_text("\n\n".join(script),encoding="utf-8")
(root/".production/captions_01.json").write_text(json.dumps(captions,ensure_ascii=False,indent=2),encoding="utf-8")
(root/".production/narration_timing_01.json").write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding="utf-8")
project["active_narration"]="audio/narration_01.wav"
project["voice"]["uniform_tempo_fit"]=tempo
(root/"project_01.json").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP08 음성 완료하는 단계 :: ",duration,flush=True)
