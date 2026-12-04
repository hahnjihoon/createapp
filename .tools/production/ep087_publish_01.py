import json
import math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/"scp_document/scp_087"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"));encoding=p["encoding"]["actual"]
seconds=round(p["duration_seconds"]);length=str(seconds//60)+"분 "+str(seconds%60)+"초";count=len(p["shots"])
final=Path(p["deliverables"]["final"]).name
style="body{margin:0;background:#0c1014;color:#edf1f3;font:16px/1.65 'Malgun Gothic',sans-serif}main{max-width:1100px;margin:auto;padding:32px 24px}h1{font-size:29px}h2{font-size:21px;color:#c6d1d6}a{color:#afd0e4}p{color:#c7d1d7}.box{padding:22px;background:#172027;border:1px solid #30414d;border-radius:13px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#2a3c48;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;background:black;margin:auto}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#172027;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d6bd87}small{color:#aab8c0}"
header='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+style+'</style><main>'
guide=header+'<p class="tag">EP.10 · SCP-087 · 01 · 여성 나레이션</p><h1>끝없는 계단</h1><p>아무리 내려가도 가까워지지 않는 울음소리</p><p>'+length+' · 1080 × 1920 · 9:16 · 30 FPS · '+str(encoding["file_MB"])+' MB</p>'
guide+='<div class="box"><video controls preload="metadata" src="'+final+'"></video></div><div class="links"><a href="'+final+'">완성 영상 MP4</a><a href="narration_01.mp3">여성 나레이션 음성</a><a href="audio_mix_01.mp3">효과음 포함 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div>'
guide+='<div class="box"><h2>낮고 침착한 여성 나레이션</h2><audio controls preload="none" src="narration_01.mp3"></audio><p>기존과 같은 속도 설정과 짧은 문장 간격을 유지했습니다. 저음을 만들려고 음성을 느리게 늘이지 않았습니다.</p></div>'
guide+='<div class="box"><h2>현장 재연과 음향</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>서로 다른 '+str(count)+'개 컷을 2~4초 간격으로 연결했습니다. 같은 이미지를 다른 컷에 재사용하지 않았으며, 일반 계단과 SCP-087의 조명 범위를 나란히 비교했습니다.</p><p>발걸음의 잔향, 먼 구조 요청, 무전 잡음과 낮은 진동음을 연결하고 마지막 세 번의 노크 후 무음으로 전환했습니다. 어린아이의 모습은 등장시키지 않습니다.</p><p>자막 중심은 화면 위에서 1440px, 아래에서 480px입니다. 일렁임과 화면 왜곡은 사용하지 않았습니다.</p></div>'
guide+='<div class="links"><a href="../images/gallery_01.html">컷별 이미지</a><a href="../gifs/gallery_01.html">컷별 움짤</a><a href="../image_prompts_01.json">내장 이미지 생성 프롬프트</a><a href="../narration_script_01.txt">음성 대본</a><a href="upload_text_01.txt">업로드 문구·출처</a></div><div class="box"><small>공식 SCP-087 문서와 세 탐사 기록을 바탕으로 재구성한 가상 재연입니다. 건축 모형·지하 단면은 구조 설명용 상상도로 표시했으며 실제 측량 자료가 아닙니다. 제89계단참의 구멍은 1.8km 도달 이전의 관측으로 구분했습니다.</small></div></main></html>'
(root/"exports/00_LATEST.html").write_text(guide,encoding="utf-8")
(root/"exports/00_LATEST.txt").write_text(p["title"]+"\n"+p["subtitle"]+"\n\n여성 나레이션 / 기존 속도 유지\n완성본: "+final+"\n길이: "+length+"\n용량: "+str(encoding["file_MB"])+" MB\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps / VBR 2-Pass\n"+str(count)+"개 서로 다른 컷 / 이미지 중복 사용 없음\n\n여성 나레이션: narration_01.mp3\n효과음 포함 음성: audio_mix_01.mp3\n자막: subtitles_01.srt\n음성 없는 영상: video_only_01.mp4\n\n전체 안내: 00_LATEST.html\n",encoding="utf-8")
for kind,field in [("images","image"),("gifs","gif")]:
    cards=[]
    for shot in p["shots"]:
        name=Path(shot[field]).name
        cards.append('<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot["id"]).zfill(2)+' · '+shot["name"]+'<br>'+str(round(shot["start"],2))+'–'+str(round(shot["end"],2))+'초</figcaption></figure>')
    (root/kind/"gallery_01.html").write_text(header+'<h1>EP.10 · 컷별 '+('이미지' if kind=="images" else '움짤')+'</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">'+''.join(cards)+'</div></main></html>',encoding="utf-8")
upload="SCP-087 | 아무리 내려가도 가까워지지 않는 울음소리, 끝없는 계단\n\n평범한 대학 건물의 관리실 문.\n그 너머에는 끝을 확인하지 못한 계단이 있습니다.\n지하200미터 아래에서 들리는 구조 요청.\n하지만 아무리 내려가도 그 거리는 좁혀지지 않았습니다.\n\n공식 문서와 탐사 기록을 바탕으로 시각적으로 재구성한 가상 재연 다큐멘터리입니다. 실제 현장 영상이나 실제 녹음 자료가 아닙니다. 건축 단면과 지하 구조는 설명용 상상도입니다.\n\n원작: SCP-087 — Zaeyde / SCP Wiki\nhttps://scp-wiki.wikidot.com/scp-087\n탐사 기록 I\nhttps://scp-wiki.wikidot.com/document-087-i\n탐사 기록 II\nhttps://scp-wiki.wikidot.com/document-087-ii\n탐사 기록 III\nhttps://scp-wiki.wikidot.com/document-087-iii\nSCP 로고: Aelanna, SCP Foundation\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n영상 각색·생성 이미지·자체 합성 음향: 본 프로젝트. 원작 기반 각색물은 CC BY-SA 3.0으로 제공됩니다.\n이미지: Codex 내장 이미지 생성. 여성 나레이션과 효과용 목소리: Microsoft Edge 온라인 음성 합성. 별도 유료 외부 API·영상 생성 서비스는 호출하지 않았습니다.\n\n#SCP #SCP087 #끝없는계단 #미스터리 #쇼츠 #릴스\n"
(root/"exports/upload_text_01.txt").write_text(upload,encoding="utf-8")
catalog=(root.parent/"catalog_11.txt").read_text(encoding="utf-8");marker="각 에피소드 exports/00_LATEST.html";a=catalog.index(marker)
catalog=catalog[:a]+"EP.10 SCP-087 끝없는 계단 — "+length+" / "+str(count)+"개 서로 다른 컷 / 여성 나레이션·기존 속도\nscp_087/exports/"+final+"\n\n"+catalog[a:]
(root.parent/"catalog_12.txt").write_text(catalog,encoding="utf-8")
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",17);sheet=Image.new("RGB",(8*135,math.ceil(count/8)*260),"#0c1014");draw=ImageDraw.Draw(sheet)
for i,shot in enumerate(p["shots"]):
    x,y=(i%8)*135,(i//8)*260;sheet.paste(Image.open(root/shot["image"]).resize((135,240)),(x,y));draw.text((x+4,y+240),str(shot["id"]).zfill(2)+" "+str(round(shot["start"],1)),font=font,fill="white")
sheet.save(root/".production/contact_sheet_01.jpg",quality=92)
print("EP10 여성 나레이션 완성본 안내 저장하는 단계 :: ",length,encoding["file_MB"],flush=True)
