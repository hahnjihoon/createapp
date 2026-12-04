import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_076"
p={"title":"SCP 기밀 다큐멘터리 EP.08","subtitle":"SCP-076 – 아벨","tagline":"죽음을 이긴 남자가 결코 이길 수 없었던 적","episode":"08","scp_number":"076","revision":"01","duration_seconds":168,"width":1080,"height":1920,"fps":30,"format":"MP4 H.264 / AAC","safe_area":{"left":100,"right":200,"top":300,"bottom":700},"subtitle_anchor":{"x":490,"y":1440},"voice":{"engine":"Microsoft Edge neural TTS","name":"ko-KR-HyunsuMultilingualNeural","rate":"+18%","pitch":"-16Hz","minimum_tempo_fit":1.06371,"maximum_tempo_fit":1.07,"extra_sentence_pause_seconds":0.042},"encoding":{"codec":"libx264","mode":"VBR 2-Pass","target_size_bytes":50000000,"min_size_bytes":45000000,"max_size_bytes":55000000,"audio_bitrate_kbps":128},"visual_policy":{"ripple":False,"mesh_warp":False,"motion_interpolation":False,"camera_jitter":False,"style":"다양한 구도와 연속 동작 프레임 · 화면 왜곡 없음"},"audio_policy":{"scene_gap_seconds":0.14,"dialogue_padding_seconds":0.16,"fill_to_fixed_duration":False,"never_slow_voice":True},"scenes":[],"dialogue":[],"shots":[],"deliverables":{"final":"exports/scp_document_ep08_scp076_01.mp4","video_only":"exports/video_only_01.mp4"}}
texts=[
("25년 만에 돌아온 남자",["25년 전, 재단은 한 남자를 죽였습니다.","그러나 그 남자는 다시 돌아왔습니다.","그는 단 하루도 늙지 않았습니다.","재단 관리 번호 SCP-076.","죽음조차 가둘 수 없는 존재, 아벨입니다."]),
("만 년 전의 석관",["19세기, 몽골에서 영국인 고고학자들이 정체불명의 석조 구조물을 발견했습니다.","제작 시기는 약 만 년 전.","내부에는 사슬로 봉인된 석관과 한 남자가 있었습니다.","귀환하던 탐사대는 전원 사망했습니다.","인류는 자신들이 무엇을 깨웠는지조차 알지 못했습니다."]),
("죽음이 끝이 아닌 존재",["아벨은 인간을 초월하는 신체 능력을 지니고 있습니다.","허공에 균열을 만들어 정체불명의 검을 꺼낼 수도 있습니다.","그러나 가장 위험한 능력은 부활입니다.","사망하면 육체는 먼지로 변하고, 다시 석관에서 형성됩니다.","짧게는 여섯 시간, 길게는 25년.","죽음은 그에게 끝이 아니었습니다."]),
("괴물을 병사로 만들다",["재단은 한때 아벨의 능력을 이용하려 했습니다.","그렇게 시작된 계획이 기동특무부대 오메가-7이었습니다.","이번에 재구성한 가상의 작전 기록에는 아벨의 동료 병사가 등장합니다.","그는 아벨에게 전투가 끝난 이후의 삶을 이야기했습니다."]),
("끝나지 않는 전쟁",["결국 오메가-7 계획은 비극적인 실패로 끝났습니다.","아벨은 다시 사망했고, 석관은 봉인되었습니다.","그러나 이번에는 부활하지 않았습니다.","하루가 지나고, 일 년이 지나도 석관은 열리지 않았습니다.","그동안 살아남은 병사의 인생은 다른 방향으로 흘러가기 시작했습니다."]),
("아벨이 잠들어 있던 25년",["병사는 결혼했고, 아이를 낳았습니다.","아이가 성장하는 모습을 지켜보며 자신도 늙어갔습니다.","수많은 계절이 지나고 세상은 변했습니다.","그리고 25년이 지난 어느 날.","아벨의 석관이 다시 열렸습니다.","그에게는 그 모든 시간이 존재하지 않았습니다."]),
("죽일 수 없는 적",["아벨에게는 복수할 상대조차 존재하지 않았습니다.","그의 옛 동료를 데려간 것은 시간이었기 때문입니다."]),
("불멸이라는 형벌",["모든 인간은 언젠가 죽음을 맞이합니다.","하지만 아벨에게는 그 마지막 순간조차 허락되지 않습니다.","그는 수없이 죽고, 수없이 돌아올 것입니다.","자신이 기억하는 모든 사람이 사라진 세계에서.","어쩌면 불멸은 신이 내린 축복이 아니라, 가장 오래 지속되는 형벌일지도 모릅니다."])]
for i,(title,lines) in enumerate(texts,1):p["scenes"].append({"id":i,"title":title,"start":0,"end":0,"lines":lines})
dialogues=[
("soldier_home",4,4,"병사: ","전쟁이 끝나면 집으로 돌아가는 거야.","ko-KR-InJoonNeural","+16%","-3Hz","soldier"),
("able_war",4,4,"아벨: ","전쟁이 끝난다는 게 무슨 뜻이지?","ko-KR-HyunsuMultilingualNeural","+15%","-8Hz","able"),
("elder_message",7,0,"옛 동료: ","아벨, 네가 깨어날 때쯤이면 나는 이 세상에 없을지도 모르겠군.","ko-KR-InJoonNeural","+15%","-7Hz","recording"),
("able_question",7,0,"아벨: ","누가 널 죽인 거지?","ko-KR-HyunsuMultilingualNeural","+15%","-8Hz","able"),
("elder_answer",7,0,"옛 동료: ","아무도 날 죽이지 않았어. 그냥 충분히 오래 살았을 뿐이야.","ko-KR-InJoonNeural","+15%","-7Hz","recording")]
for identifier,scene,after,prefix,text,voice,rate,pitch,kind in dialogues:p["dialogue"].append({"id":identifier,"scene":scene,"after_line":after,"caption_prefix":prefix,"text":text,"voice":voice,"rate":rate,"pitch":pitch,"type":kind})
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
print("EP08 제작 설정 저장하는 단계 :: ",root)
