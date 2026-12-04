import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_087"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
names=["campus","structure","light_test","acoustics","expedition_one","expedition_two","expedition_three","first_return","third_end","prohibition","detail_evidence","depth_visual"]
assets={name:{"path":"images/source/"+name+"_01.png","type":"atlas","grid":[2,2]} for name in names}
assets["light_comparison"]={"path":"images/source/light_test_01.png","type":"comparison","grid":[2,2],"poses":[2,3]}
layouts=[
[("campus",0),("campus",1),("campus",2),("campus",3)],
[("structure",0),("structure",1),("structure",2),("structure",3),("depth_visual",0)],
[("light_test",0),("light_test",1),("light_comparison",None),("depth_visual",3),("detail_evidence",0)],
[("acoustics",0),("acoustics",1),("depth_visual",2),("acoustics",2),("acoustics",3)],
[("expedition_one",0),("expedition_one",2),("expedition_one",3),("first_return",0),("first_return",1),("first_return",2)],
[("expedition_two",0),("expedition_two",1),("expedition_two",2),("expedition_two",3),("detail_evidence",1)],
[("expedition_three",0),("expedition_three",2),("expedition_three",3),("expedition_three",1),("third_end",0),("third_end",1),("third_end",2),("third_end",3)],
[("prohibition",0),("prohibition",1),("prohibition",2),("prohibition",3),("depth_visual",1),("detail_evidence",3)]]
p["shots"]=[];used=[]
for scene,layout in zip(p["scenes"],layouts):
    first,last=round(scene["start"]*30),round(scene["end"]*30)
    bounds=[round(first+(last-first)*i/len(layout)) for i in range(len(layout)+1)]
    if scene["id"]==8:
        last_door=last-120
        bounds=[round(first+(last_door-first)*i/5) for i in range(6)]+[last]
    for j,(name,pose) in enumerate(layout):
        keys=[("light_test",2),("light_test",3)] if name=="light_comparison" else [(name,pose)]
        for key in keys:
            if key in used:raise RuntimeError("동일 이미지 재사용 발견: "+str(key))
            used.append(key)
        a,b=bounds[j],bounds[j+1]
        if not 60<=b-a<=120:raise RuntimeError("2~4초 컷 길이 확인 필요: "+str((name,(b-a)/30)))
        number=len(p["shots"])+1;stem="cut_"+str(number).zfill(2)+"_"+name+"_01"
        shot={"id":number,"scene":scene["id"],"name":name,"pose":pose,"start":a/30,"end":b/30,"frames":b-a,"image":"images/"+stem+".png","clip":"clips/"+stem+".mp4","gif":"gifs/"+stem+".gif"}
        if name in ["structure"] or (name=="campus" and pose==3) or (name=="depth_visual" and pose in [0,1]) or (name=="expedition_three" and pose==3):shot["illustration_label"]="구조 설명용 상상도"
        if name=="structure" and pose==1:shot["label"]="구간당 13개 계단 · 경사 38°"
        if name=="structure" and pose==2:shot["label"]="계단참에서 180° 회전"
        if name=="depth_visual" and pose==0:shot["label"]="최대 깊이: 확인 불가"
        if name=="light_comparison":shot["comparison_labels"]=["일반 계단","SCP-087"]
        if name=="light_test" and pose==1:shot["label"]="75W보다 강한 조명도 효과 없음"
        if name=="acoustics" and pose==2:shot["label"]="음원 추정 거리: 약 200m"
        if name=="expedition_one" and pose==0:shot["label"]="탐사 I · D-8432"
        if name=="expedition_two" and pose==3:shot["label"]="탐사 II / 탐사 III · 조명 흔적 비교"
        if name=="expedition_three" and pose==0:shot["label"]="탐사 III · D-9884 · 여성 · 23세"
        if name=="expedition_three" and pose==2:shot["label"]="하강 초기 관측 · 제89계단참"
        if name=="expedition_three" and pose==3:shot["label"]="이후 도달 깊이: 지하 약 1,800m"
        if name=="third_end" and pose==3:shot["label"]="SIGNAL LOST · 연결 실패"
        if name=="prohibition" and pose==0:shot["label"]="탐사 IV · 세부 기록 비공개"
        if name=="prohibition" and pose==3:shot["label"]="문 안쪽: 산업용 방음재 6cm"
        p["shots"].append(shot)
p["visual_policy"]["unique_final_images"]=len(p["shots"])
p["visual_policy"]["unique_source_views"]=len(used)
(root/"assets_01.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
prompts=[json.loads(path.read_text(encoding="utf-8")) for path in sorted((root/"prompts").glob("*_01.json"))]
(root/"image_prompts_01.json").write_text(json.dumps({"generator":"built-in image_gen","paid_external_api":False,"prompts":prompts},ensure_ascii=False,indent=2),encoding="utf-8")
print("EP10 서로 다른 컷 구성 저장하는 단계 :: ",len(p["shots"]),p["duration_seconds"],flush=True)
