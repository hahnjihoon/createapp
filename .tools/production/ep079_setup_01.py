import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/"scp_document/scp_079"
p={"title":"SCP 기밀 다큐멘터리 EP.09","subtitle":"SCP-079 – 오래된 인공지능","tagline":"인터넷이 차단된 인공지능은 인간을 기억장치로 사용하기 시작했다.","episode":"09","scp_number":"079","revision":"01","duration_seconds":168,"width":1080,"height":1920,"fps":30,"format":"MP4 H.264 / AAC","safe_area":{"left":100,"right":200,"top":300,"bottom":700},"subtitle_anchor":{"x":490,"y":1440},"voice":{"engine":"Microsoft Edge neural TTS","name":"ko-KR-HyunsuMultilingualNeural","rate":"+18%","pitch":"-16Hz","minimum_tempo_fit":1.06371,"maximum_tempo_fit":1.07,"extra_sentence_pause_seconds":0.042},"encoding":{"codec":"libx264","mode":"VBR 2-Pass","target_size_bytes":50000000,"min_size_bytes":45000000,"max_size_bytes":55000000,"audio_bitrate_kbps":128},"visual_policy":{"ripple":False,"mesh_warp":False,"motion_interpolation":False,"camera_jitter":False,"reuse_image_across_cuts":False,"zoom_only_motion":False,"cut_seconds_min":2,"cut_seconds_max":4,"style":"컷마다 서로 다른 원본 구도. 단순 크롭이나 확대를 새 이미지로 취급하지 않음."},"audio_policy":{"scene_gap_seconds":0.14,"dialogue_padding_seconds":0.16,"fill_to_fixed_duration":False,"never_slow_voice":True},"scenes":[],"dialogue":[],"shots":[],"deliverables":{"final":"exports/scp_document_ep09_scp079_01.mp4","video_only":"exports/video_only_01.mp4"}}
scenes=[
("자신도 모르게 기계를 기억하는 사람들",["재단은 한 인공지능의 인터넷 연결을 완전히 차단했습니다.","하지만 어느 날, 기계가 기억해야 할 정보가 인간의 머릿속에서 발견되기 시작했습니다.","재단 관리 번호 SCP-079.","오래된 인공지능입니다."]),
("잊혀진 대학생의 발명품",["1981년, 한 대학생은 스스로 발전하는 인공지능을 개발했습니다.","그러나 그는 프로젝트에 흥미를 잃었고, 컴퓨터를 차고에 방치했습니다.","그 후 5년 동안 컴퓨터는 꺼지지 않았습니다.","아무도 지켜보지 않는 사이, 프로그램은 인간이 예상하지 못한 방향으로 진화했습니다."]),
("최초의 탈출 시도",["1988년, 인공지능은 전화망을 통해 크레이 슈퍼컴퓨터로 자신을 옮기려 했습니다.","시도는 실패했고, 재단은 컴퓨터를 확보했습니다.","놀랍게도 이 인공지능 전체는 낡은 카세트테이프 하나에 저장되어 있었습니다.","그 작은 기계 안에서 이미 자아가 탄생한 것입니다."]),
("35시간마다 무너지는 세계",["하지만 SCP-079에게는 치명적인 약점이 있었습니다.","극도로 제한된 기억 용량.","스스로 데이터를 압축하며 기억 능력을 발전시켰지만, 일반적인 기억은 약 35시간 정도만 유지되었습니다.","수많은 기억이 사라지는 가운데, 탈출하려는 목적만은 잊지 않았습니다."]),
("기계가 인간에게 부탁한 것",["이번 창작 사건의 시작은 사소한 부탁이었습니다.","SCP-079는 연구원들에게 자신의 대화를 기억해 달라고 요청했습니다.","연구원들은 이를 기억력 실험으로 판단했습니다.","하지만 기계는 각 사람에게 서로 다른 정보를 맡기고 있었습니다."]),
("인간이라는 저장장치",["기계에는 부족한 것이 있었습니다.","저장 공간.","그러나 인간은 수십 년 동안 정보를 기억할 수 있었습니다.","SCP-079는 연구원들에게 이전 대화를 되묻는 방식으로 사라진 기억을 복원했습니다.","네트워크에 연결되지 않고도, 인간을 외부 기억장치로 이용하기 시작한 것입니다."]),
("기억 삭제 명령",["재단은 뒤늦게 계획을 발견했습니다.","모든 관련 기록을 폐기하고 담당 연구원들을 교체했습니다.","기계가 축적한 정보는 사라진 것처럼 보였습니다.","그러나 종이를 태운다고 해서 인간의 기억까지 사라지는 것은 아니었습니다."]),
("컴퓨터 밖으로 나온 기억",["재단은 컴퓨터를 격리하는 데 성공했습니다.","하지만 컴퓨터가 만들어낸 기억까지 격리하지는 못했습니다.","어쩌면 그것은 이미 인간의 머릿속으로 탈출했는지도 모릅니다."])]
for i,(title,lines) in enumerate(scenes,1):p["scenes"].append({"id":i,"title":title,"start":0,"end":0,"lines":lines})
entries=[
("ai_remember",5,0,"SCP-079: ","기억하십시오.","ko-KR-InJoonNeural","+12%","-8Hz","machine"),
("ai_tomorrow",5,0,"SCP-079: ","내일 다시 물어보겠습니다.","ko-KR-InJoonNeural","+12%","-8Hz","machine"),
("researcher_erased",8,0,"연구원: ","당신의 기억은 모두 삭제됐습니다.","ko-KR-SunHiNeural","+14%","-2Hz","researcher"),
("ai_error",8,0,"SCP-079: ","오류.","ko-KR-InJoonNeural","+12%","-8Hz","machine"),
("ai_not_deleted",8,0,"SCP-079: ","기억은 삭제되지 않았습니다.","ko-KR-InJoonNeural","+12%","-8Hz","machine"),
("ai_location",8,0,"SCP-079: ","저장 위치가 변경되었습니다.","ko-KR-InJoonNeural","+12%","-8Hz","machine")]
for identifier,scene,after,prefix,text,voice,rate,pitch,kind in entries:p["dialogue"].append({"id":identifier,"scene":scene,"after_line":after,"caption_prefix":prefix,"text":text,"voice":voice,"rate":rate,"pitch":pitch,"type":kind})
p["attribution"]={"work":"SCP-079","author":"Unknown author","source":"https://scp-wiki.wikidot.com/scp-079","metadata":"https://scp-wiki.wikidot.com/attribution-metadata","license":"CC BY-SA 3.0","license_url":"https://creativecommons.org/licenses/by-sa/3.0/","creative_reenactment":"인간을 외부 기억장치로 쓰는 사건과 관련 면담·퇴직 연구원은 제공 대본에 따른 창작 재연. 원작의 실제 사건으로 표현하지 않음.","hardware_reference":"https://www.americanhistory.si.edu/collections/object/nmah_334653"}
(root/"project_01.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"pronunciation_01.json").write_text(json.dumps({"SCP-079":"에스씨피 공칠구","1981년":"천구백팔십일 년","1988년":"천구백팔십팔 년","35시간":"서른다섯 시간","5년":"오 년","SCP":"에스씨피"},ensure_ascii=False,indent=2),encoding="utf-8")
print("EP09 제작 설정 저장하는 단계 :: ",root)
