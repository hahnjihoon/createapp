import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_106"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
p["voice"]["direction"]="기존에 승인한 중후한 남성 음색. 수치와 설명을 명확하게 전달하는 자연스러운 표준 낭독. 음성을 늘이거나 긴 공백을 추가하지 않음."
names=["emergence","appearance","origin_records","behavior","corrosion_materials","anatomy_detail","phasing","pocket_dimension","weakness","containment_aux","ending"]
assets={name:{"path":"images/source/"+name+"_01.png","type":"atlas","grid":[2,2]} for name in names}
assets["appearance"]["path"]="images/source/appearance_02.png"
assets["behavior"]["path"]="images/source/behavior_02.png"
assets["containment_hero"]={"path":"images/source/containment_hero_02.png","type":"atlas","grid":[2,2]}
layouts=[
[("emergence",0),("emergence",1),("emergence",2),("emergence",3)],
[("appearance",0),("appearance",1),("appearance",2),("appearance",3)],
[("origin_records",0),("origin_records",1),("origin_records",2),("origin_records",3)],
[("behavior",0),("behavior",1),("behavior",2),("behavior",3)],
[("corrosion_materials",0),("anatomy_detail",2),("corrosion_materials",1),("corrosion_materials",2),("corrosion_materials",3)],
[("phasing",0),("phasing",1),("phasing",2),("phasing",3)],
[("pocket_dimension",0),("pocket_dimension",1),("pocket_dimension",2),("pocket_dimension",3)],
[("anatomy_detail",3),("weakness",0),("weakness",1),("weakness",2),("weakness",3)],
[("containment_hero",0),("containment_hero",1),("containment_hero",2),("containment_aux",2),("containment_aux",3),("containment_hero",3)],
[("ending",0),("ending",2),("ending",3)]]
labels={
("appearance",0):"형태: 인간형 생물체",
("appearance",1):"외형: 부패한 노인",
("appearance",2):"신장·체중·실제 나이: 불명",
("appearance",3):"신체 표면: 검은 점액질",
("origin_records",0):"기원·탄생 경위: 불명",
("origin_records",1):"생물학적 분류: 불명",
("origin_records",2):"과거 인간 신분: 확인되지 않음",
("origin_records",3):"차원의 기원·생성 주체: 미확인",
("behavior",0):"민첩성: 높지 않음",
("behavior",1):"수직 표면 이동: 가능",
("behavior",2):"천장 역방향 매달리기: 가능",
("behavior",3):"최대 관측 휴면 기간: 3개월",
("corrosion_materials",0):"물질 부식 · 대상: 모든 고체",
("anatomy_detail",2):"접촉 후 수 초 내 부식 시작",
("corrosion_materials",1):"금속: 녹·검은 점액질",
("corrosion_materials",2):"콘크리트: 균열·물리적 분해",
("corrosion_materials",3):"부식 지속: 약 6시간",
("phasing",0):"고체 물질 통과",
("phasing",1):"물질 내부로 소실",
("phasing",2):"잔류 흔적: 부식성 점액질",
("phasing",3):"연결된 표면에서 재출현 가능",
("pocket_dimension",0):"제한 관측: 방 및 복도",
("pocket_dimension",1):"세부 구조: 확정되지 않음",
("pocket_dimension",2):"시간·공간·지각 통제: 추정",
("pocket_dimension",3):"외부 통신: 심각한 품질 저하",
("anatomy_detail",3):"직접 물리적 손상: 효과 확인되지 않음",
("weakness",0):"갑작스러운 강한 빛",
("weakness",1):"회피 반응 · 신체 손상으로 확인되지 않음",
("weakness",2):"납: 통과 저항 / 다층 구조: 이동 지연",
("weakness",3):"유체: 일시적 혼란 유발",
("containment_hero",0):"격리 등급: KETER · 개정 11-8",
("containment_hero",1):"납 내장 강철 40겹 · 층간 ≥36cm",
("containment_hero",2):"비접촉 전자기 부양 · 표면과 ≥60cm",
("containment_aux",0):"보조 구형 격리 공간: 16개",
("containment_aux",2):"보조 구형 격리 공간: 16개",
("containment_aux",3):"전체 조명 광속: ≥80,000lm",
("containment_hero",3):"감시 체계: 24시간"}
p["shots"]=[];used=[]
for scene,layout in zip(p["scenes"],layouts):
    first,last=round(scene["start"]*30),round(scene["end"]*30)
    boundaries=[round(first+(last-first)*i/len(layout)) for i in range(len(layout)+1)]
    for j,(name,pose) in enumerate(layout):
        key=(name,pose)
        if key in used:raise RuntimeError("동일 이미지 재사용 발견: "+str(key))
        used.append(key);a,b=boundaries[j],boundaries[j+1]
        if not 60<=b-a<=120:raise RuntimeError("2~4초 컷 길이 확인 필요: "+str((name,(b-a)/30)))
        number=len(p["shots"])+1;stem="cut_"+str(number).zfill(2)+"_"+name+"_01"
        shot={"id":number,"scene":scene["id"],"name":name,"pose":pose,"start":a/30,"end":b/30,"frames":b-a,"image":"images/"+stem+".png","clip":"clips/"+stem+".mp4","gif":"gifs/"+stem+".gif"}
        if key in labels and not (name in ["appearance","behavior"] and pose<3):shot["label"]=labels[key]
        if name=="appearance" and pose==3:shot["label"]="신장·체중·실제 나이: 불명"
        if name=="behavior" and pose==3:shot["info_y"]=500
        if scene["id"] in [1,4,5,6,8,10]:shot["reconstruction_label"]="능력·특성 설명용 재구성"
        if scene["id"]==7:shot["reconstruction_label"]="제한 관측 기반 재구성 · 세부 구조 미확정"
        if scene["id"]==9:shot["reconstruction_label"]="개정 11-8 · 격리 구조 재구성"
        if name=="containment_aux" and pose==2:shot["diagram"]="containment_16"
        p["shots"].append(shot)
p["title_reveal_seconds"]=next(s["start"] for s in p["shots"] if s["name"]=="emergence" and s["pose"]==2)
p["visual_policy"]["unique_final_images"]=len(used)
(root/"assets_01.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
prompts=[json.loads(path.read_text(encoding="utf-8")) for path in sorted((root/"prompts").glob("*.json"))]
(root/"image_prompts_01.json").write_text(json.dumps({"generator":"built-in image_gen","paid_external_api":False,"prompts":prompts},ensure_ascii=False,indent=2),encoding="utf-8")
print("EP12 서로 다른 컷 구성 저장하는 단계 :: ",len(used),p["duration_seconds"],flush=True)
