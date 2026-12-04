import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_076"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
names=["characters","coffin","ocean","underwater","elder","mongolia","ship","awakening","battle","blade","dust","campfire","training","failure","family","aging","monitor","cemetery","civilizations","blade_vanish"]
singles=["characters","coffin","ocean","underwater","elder","cemetery"]
assets={name:{"path":"images/source/"+name+"_01.png","type":"single" if name in singles else "atlas"} for name in names}
assets["evacuation"]={"path":"images/source/evacuation_01.png","type":"single"}
assets["family"]={"path":"images/source/wedding_01.png","type":"sequence","sequence":[{"path":"images/source/"+n+"_01.png"} for n in ["wedding","newborn","newborn","school"]]}
assets["dust"]={"path":"images/source/dust_portrait_01.png","type":"sequence","sequence":[{"path":"images/source/dust_01.png","box":[0,0,1,.25]},{"path":"images/source/dust_portrait_01.png"},{"path":"images/source/dust_portrait_01.png"},{"path":"images/source/dust_01.png","box":[0,.75,1,1]}]}
layouts=[
[("ocean",None),("underwater",None),("awakening",[0,1,2,3]),("elder",None)],
[("mongolia",[0]),("mongolia",[1,2]),("mongolia",[3]),("ship",[0,1,2,3])],
[("battle",[0,1,2,3]),("blade",[0,1,2,3]),("dust",[0,1,2,3]),("coffin",None),("awakening",[0,1,2,3])],
[("training",[0]),("training",[1,2]),("training",[3]),("campfire",[0,1]),("campfire",[2,3])],
[("evacuation",None),("dust",[1,2,3]),("coffin",None),("elder",None)],
[("family",[0,1]),("family",[2,3]),("aging",[0,1,2,3]),("coffin",None),("awakening",[1,2,3])],
[("monitor",[0]),("monitor",[1]),("monitor",[2]),("elder",None),("monitor",[3])],
[("cemetery",None),("civilizations",[0,1,2,3]),("blade_vanish",[0,1,2,3]),("underwater",None),("awakening",[3,2,1,0])]]
p["shots"]=[]
for scene,layout in zip(p["scenes"],layouts):
    a,b=round(scene["start"]*30),round(scene["end"]*30)
    for j,(name,poses) in enumerate(layout):
        first=round(a+(b-a)*j/len(layout));last=round(a+(b-a)*(j+1)/len(layout))
        n=len(p["shots"])+1;stem="cut_"+str(n).zfill(2)+"_"+name+"_01"
        shot={"id":n,"scene":scene["id"],"name":name,"start":first/30,"end":last/30,"frames":last-first,"image":"images/"+stem+".png","clip":"clips/"+stem+".mp4","gif":"gifs/"+stem+".gif"}
        if poses is not None:shot["poses"]=poses
        if name=="training" and poses==[0]:shot["centering"]=[.35,.5]
        p["shots"].append(shot)
p["attribution"]={"work":"SCP-076","author":"Kain Pathos Crow","rewrite":"DrClef","source":"https://scp-wiki.wikidot.com/scp-076","metadata":"https://scp-wiki.wikidot.com/attribution-metadata","license":"CC BY-SA 3.0","license_url":"https://creativecommons.org/licenses/by-sa/3.0/","creative_reenactment":"동료 병사의 인생과 25년 후 만남은 제공 대본에 따른 창작 재연"}
(root/"assets_01.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
print("대사에 맞춘 컷 구성 저장하는 단계 :: ",len(p["shots"]),p["duration_seconds"])
