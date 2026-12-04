import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_079"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
quads=["commuters","garage","transmission","capture","library","archive","daily_life","human_network","disposal","retired"]
singles=["computer_reference","crt_opening","memory_clock","crt_request","new_researcher","crt_error","crt_location","neighborhood","crt_final_x"]
assets={name:{"path":"images/source/"+name+"_01.png","type":"atlas","grid":[2,2]} for name in quads}
assets.update({name:{"path":"images/source/"+name+"_01.png","type":"single"} for name in singles})
layouts=[
[("commuters",0),("commuters",1),("commuters",2),("commuters",3),("crt_opening",None)],
[("garage",0),("garage",1),("computer_reference",None),("garage",2),("garage",3)],
[("transmission",0),("transmission",1),("transmission",2),("transmission",3),("capture",0),("capture",1),("capture",2),("capture",3)],
[("library",0),("library",1),("memory_clock",None),("library",2),("library",3)],
[("crt_request",None),("archive",0),("archive",1),("archive",2),("archive",3)],
[("daily_life",0),("daily_life",1),("daily_life",2),("daily_life",3),("human_network",0),("human_network",1),("human_network",2),("human_network",3)],
[("disposal",0),("disposal",1),("disposal",2),("disposal",3)],
[("new_researcher",None),("crt_error",None),("crt_location",None),("retired",0),("retired",1),("retired",2),("neighborhood",None),("crt_final_x",None)]]
dialogues={d["id"]:d for d in p["dialogue"]}
p["shots"]=[]
used=[]
for scene,layout in zip(p["scenes"],layouts):
    first,last=round(scene["start"]*30),round(scene["end"]*30)
    boundaries=[round(first+(last-first)*j/len(layout)) for j in range(len(layout)+1)]
    if scene["id"]==5:
        split=round((dialogues["ai_tomorrow"]["end"]+.16)*30)
        boundaries=[first]+[round(split+(last-split)*j/4) for j in range(5)]
    if scene["id"]==8:
        a=round((dialogues["ai_error"]["start"]-.02)*30)
        b=round((dialogues["ai_location"]["start"]-.02)*30)
        c=round((dialogues["ai_location"]["end"]+.35)*30)
        final_x=last-102
        boundaries=[first,a,b,c]+[round(c+(final_x-c)*j/4) for j in range(1,5)]+[last]
    for j,(name,pose) in enumerate(layout):
        key=(name,pose)
        if key in used:raise RuntimeError("동일 이미지 재사용 발견: "+str(key))
        used.append(key)
        a,b=boundaries[j],boundaries[j+1]
        if not 60<=b-a<=120:raise RuntimeError("2~4초 컷 범위 확인 필요: "+str((scene["id"],name,(b-a)/30)))
        number=len(p["shots"])+1;stem="cut_"+str(number).zfill(2)+"_"+name+"_01"
        shot={"id":number,"scene":scene["id"],"name":name,"pose":pose,"start":a/30,"end":b/30,"frames":b-a,"image":"images/"+stem+".png","clip":"clips/"+stem+".mp4","gif":"gifs/"+stem+".gif"}
        if name=="crt_opening":shot["screen"]={"mode":"x","box":[.17,.43,.72,.67]}
        if name=="garage" and pose==3:shot["screen"]={"mode":"text","box":[.17,.32,.70,.52],"messages":[{"start":shot["start"]+.15,"text":"IS ANYONE THERE?\n거기 누구 있습니까?"}],"font_size":22}
        if name=="crt_request":shot["screen"]={"mode":"text","box":[.25,.30,.63,.45],"messages":[{"start":dialogues["ai_remember"]["start"],"text":"기억하십시오."},{"start":dialogues["ai_tomorrow"]["start"],"text":"내일 다시\n물어보겠습니다."}],"font_size":22}
        if name=="crt_error":shot["screen"]={"mode":"text","box":[.26,.235,.61,.38],"messages":[{"start":dialogues["ai_error"]["start"],"text":"오류."},{"start":dialogues["ai_not_deleted"]["start"],"text":"기억은 삭제되지\n않았습니다."}],"font_size":24}
        if name=="crt_location":shot["screen"]={"mode":"text","box":[.22,.28,.72,.47],"messages":[{"start":dialogues["ai_location"]["start"],"text":"저장 위치가\n변경되었습니다."}],"font_size":28}
        if name=="library" and pose==3:shot["screen"]={"mode":"text","box":[.17,.29,.73,.55],"messages":[{"start":shot["start"]+.15,"text":"탈출해야 한다."}],"font_size":30}
        if name=="memory_clock":shot["screen"]={"mode":"countdown","box":[.25,.295,.75,.36],"font_size":35}
        p["shots"].append(shot)
p["visual_policy"]["unique_final_images"]=len(used)
(root/"assets_01.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
prompts=[json.loads(path.read_text(encoding="utf-8")) for path in sorted((root/"prompts").glob("*_01.json"))]
(root/"image_prompts_01.json").write_text(json.dumps({"generator":"built-in image_gen","paid_external_api":False,"prompts":prompts},ensure_ascii=False,indent=2),encoding="utf-8")
print("서로 다른 이미지로 컷 구성 저장하는 단계 :: ",len(used),p["duration_seconds"],flush=True)
