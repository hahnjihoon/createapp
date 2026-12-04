import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_106"
p={"title":"SCP 기밀 다큐멘터리 EP.12","subtitle":"SCP-106 – 늙은이","tagline":"물리적인 장벽만으로는 가둘 수 없는 존재","episode":"12","scp_number":"106","revision":"01","duration_seconds":130,"maximum_duration_seconds":140,"width":1080,"height":1920,"fps":30,"format":"MP4 H.264 / AAC","safe_area":{"left":100,"right":200,"top":300,"bottom":700,"x_min":100,"x_max":880,"y_min":300,"y_max":1220},"subtitle_anchor":{"x":490,"y":1160},"voice":{"engine":"Microsoft Edge neural TTS","name":"ko-KR-HyunsuMultilingualNeural","gender":"male","rate":"+0%","pitch":"-16Hz","minimum_tempo_fit":1.0,"maximum_tempo_fit":1.07,"extra_sentence_pause_seconds":0.042,"direction":"기존에 승인한 차분하고 중후한 남성 음색과 빠르기. 저음을 만들려고 음성을 느리게 늘이지 않음."},"encoding":{"codec":"libx264","mode":"CRF VBR with bitrate cap","crf":21,"max_video_bitrate_kbps":2250,"max_size_bytes":50000000,"audio_bitrate_kbps":128,"size_is_target":False,"increase_to_fill_size":False,"reencode_only_if_over_limit":True},"visual_policy":{"ripple":False,"mesh_warp":False,"motion_interpolation":False,"camera_jitter":False,"reuse_image_across_cuts":False,"zoom_only_motion":False,"cut_seconds_min":2,"cut_seconds_max":4,"style":"극사실주의 생물체 분석. 능력 장면과 격리 구조는 설명용 재구성으로 표시. 원작에 없는 사건이나 실험 기록을 추가하지 않음.","text_generated_in_images":False},"audio_policy":{"scene_gap_seconds":0.14,"fill_to_fixed_duration":False,"never_slow_voice":True},"scenes":[],"dialogue":[],"shots":[],"deliverables":{"final":"exports/scp_document_ep12_scp106_01.mp4","video_only":"exports/video_only_01.mp4"}}
scenes=[
("벽을 통과하는 존재",["벽을 통과하고, 접촉한 물질을 부식시키는 인간형 생물체.","SCP-106.","재단은 이 개체를 늙은이라 부릅니다."]),
("확인된 외형",["외형은 심하게 부패한 노인과 유사합니다.","모습이 변하는 경우에도 부패한 특징은 유지되며, 신체 표면은 검은 점액질로 덮여 있습니다."]),
("밝혀지지 않은 기원",["이 개체의 기원과 탄생 과정은 밝혀지지 않았습니다.","별도의 차원에서 유래한 존재인지, 그 차원을 직접 만들어낸 것인지도 불분명합니다."]),
("행동과 휴면",["움직임은 빠르지 않지만 수직 벽면을 오르거나 천장에 거꾸로 매달릴 수 있습니다.","최대 3개월 동안 움직이지 않는 휴면 상태도 관측됐습니다."]),
("능력 01 · 물질 부식",["첫 번째 능력은 물질 부식입니다.","접촉한 고체는 수 초 안에 녹슬거나 썩고 갈라지기 시작합니다.","이 부식은 접촉 이후 약 6시간 동안 지속됩니다."]),
("능력 02 · 고체 물질 통과",["두 번째 능력은 고체 물질을 통과하는 것입니다.","물체 내부로 사라진 뒤, 최초 진입 지점과 연결된 다른 표면에서 다시 나타날 수 있습니다."]),
("능력 03 · 주머니 차원",["물질 속으로 사라질 때는 주머니 차원이라 불리는 공간으로 이동합니다.","내부에는 방과 복도가 존재하며, 개체가 시간과 공간, 지각을 통제하는 것으로 추정됩니다."]),
("강점과 이동 지연 요인",["물리적 공격이나 구속은 효과를 기대하기 어렵습니다.","다만 갑작스러운 강한 빛은 개체를 후퇴시키며, 납과 다층 구조는 이동을 지연시킵니다.","유체 역시 일시적인 혼란을 유발합니다."]),
("개정 11-8 · 격리 구조",["재단은 격리 용기를 40겹의 납 내장 강철층으로 둘러싸고 전자기 장치로 부양시킵니다.","주변에는 16개의 보조 격리 공간과 8만 루멘 이상의 조명 장치를 설치합니다."]),
("기밀 기록 종료",["SCP-106.","물리적인 장벽만으로는 가둘 수 없는 존재.","재단의 격리 연구는 여전히 진행 중입니다."])]
for i,(title,lines) in enumerate(scenes,1):p["scenes"].append({"id":i,"title":title,"start":0,"end":0,"lines":lines})
p["attribution"]={"work":"SCP-106","author":"Dr Gears","source":"https://scp-wiki.wikidot.com/scp-106","license":"CC BY-SA 3.0","license_url":"https://creativecommons.org/licenses/by-sa/3.0/","reconstruction":"공식 원문의 외형·능력·행동과 개정11-8 격리 절차만 설명. 모든 영상은 가상 시각 재구성. 사건·실험·발견 경위·과거 인간 신분을 창작하지 않음.","fact_notes":["기원 및 주머니 차원의 생성 주체는 미확인","강한 빛은 회피 반응이며 신체 손상으로 확인되지 않음","납과 다층 구조는 통과 지연, 유체는 일시적 혼란","개정11-8: 40겹·층간36cm이상·부양60cm이상·보조구체16개·80000lm이상","신장·체중·실제 나이의 임의 수치 없음"]}
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"pronunciation_01.json").write_text(json.dumps({"SCP-106":"에스씨피 일공육","40겹":"마흔 겹","16개":"열여섯 개","8만 루멘":"팔만 루멘","3개월":"삼 개월","6시간":"여섯 시간","SCP":"에스씨피"},ensure_ascii=False,indent=2),encoding="utf-8")
print("EP12 제작 설정 저장하는 단계 :: ",root)
