import html
import json
import math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/"scp_document/scp_079"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
encoding=p["encoding"]["actual"]
seconds=round(p["duration_seconds"])
length=str(seconds//60)+"분 "+str(seconds%60)+"초"
final=Path(p["deliverables"]["final"]).name
style="body{margin:0;background:#0b1013;color:#e9eff0;font:16px/1.65 'Malgun Gothic',sans-serif}main{max-width:1100px;margin:auto;padding:32px 24px}h1{font-size:29px}h2{font-size:21px;color:#c5d6d7}a{color:#afd7d6}p{color:#c3d0d2}.box{padding:22px;background:#142024;border:1px solid #2b4347;border-radius:13px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#294047;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;background:black;margin:auto}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#142024;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}.tag{color:#d6b985}small{color:#a4b3bd}"
header='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+style+'</style><main>'
guide=header+'<p class="tag">EP.09 · SCP-079 · 01</p><h1>오래된 인공지능</h1><p>인터넷이 차단된 인공지능은 인간을 기억장치로 사용하기 시작했다.</p><p>'+length+' · 1080 × 1920 · 9:16 · 30 FPS · '+str(encoding["file_MB"])+' MB</p>'
guide+='<div class="box"><video controls preload="metadata" src="'+final+'"></video></div><div class="links"><a href="'+final+'">완성 영상 MP4</a><a href="audio_mix_01.mp3">효과음 포함 음성</a><a href="narration_01.mp3">나레이션·대사 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div>'
guide+='<div class="box"><h2>48개 서로 다른 컷</h2><p>같은 이미지를 다른 컷에 재사용하지 않았습니다. 컷 길이는 2~4초이며, 같은 컴퓨터가 나와도 구도와 상황이 다른 장면을 사용했습니다. 단순 확대나 크롭을 새 컷으로 취급하지 않았습니다.</p><p>일렁임·화면 왜곡 없이 편집했습니다. 자막 중심은 화면 위에서 1440px, 아래에서 480px입니다.</p></div>'
guide+='<div class="box"><h2>음성</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>승인한 중후한 한국어 남성 나레이터의 음색과 속도를 유지했습니다. SCP-079는 별도의 기계 음성으로 읽고 실제 발화 시점에 모니터 문자가 출력됩니다.</p><p>대사 사이의 긴 공백을 줄였습니다. 컴퓨터·카세트·전자 신호·초침·종이 소각 효과음을 연결했으며, 마지막 X 표시 후에는 대본에 따라 무음으로 전환합니다.</p></div>'
guide+='<div class="links"><a href="../images/gallery_01.html">컷별 이미지</a><a href="../gifs/gallery_01.html">컷별 움짤</a><a href="../image_prompts_01.json">내장 이미지 생성 프롬프트</a><a href="../narration_script_01.txt">음성 대본</a><a href="upload_text_01.txt">업로드 문구·출처</a></div><div class="box"><small>인간을 외부 기억장치로 이용하는 사건은 제공 대본에 따른 창작 재연입니다. 원작 설정과 사건 각색을 구분해 표시했습니다.</small></div></main></html>'
(root/"exports/00_LATEST.html").write_text(guide,encoding="utf-8")
(root/"exports/00_LATEST.txt").write_text(p["title"]+"\n"+p["subtitle"]+"\n\n완성본: "+final+"\n길이: "+length+"\n용량: "+str(encoding["file_MB"])+" MB\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps / VBR 2-Pass\n48개 서로 다른 컷 / 이미지 중복 사용 없음\n\n음성: audio_mix_01.mp3\n나레이션·대사: narration_01.mp3\n자막: subtitles_01.srt\n음성 없는 영상: video_only_01.mp4\n\n전체 안내: 00_LATEST.html\n",encoding="utf-8")
for kind,field in [("images","image"),("gifs","gif")]:
    cards=[]
    for shot in p["shots"]:
        name=Path(shot[field]).name
        cards.append('<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot["id"]).zfill(2)+' · '+shot["name"]+'<br>'+str(round(shot["start"],2))+'–'+str(round(shot["end"],2))+'초</figcaption></figure>')
    (root/kind/"gallery_01.html").write_text(header+'<h1>EP.09 · 컷별 '+('이미지' if kind=="images" else '움짤')+'</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">'+''.join(cards)+'</div></main></html>',encoding="utf-8")
upload="SCP-079 | 인터넷을 끊었더니 인간을 기억장치로 쓰기 시작한 AI\n\n인터넷이 완전히 차단된 오래된 인공지능.\n기계가 잊은 정보가 인간의 머릿속에 남기 시작했습니다.\n기계를 가둘 수는 있다. 그러나 정보를 가둘 수 있는가.\n\nSCP-079 원문 설정을 바탕으로 한 창작 다큐멘터리입니다. 인간을 외부 기억장치로 이용하는 사건과 관련 면담·연구원은 창작 재연입니다.\n\n원작: SCP-079 — Unknown author / SCP Wiki\nhttps://scp-wiki.wikidot.com/scp-079\n저자 정보: https://scp-wiki.wikidot.com/attribution-metadata\n기기 외형 참고: Smithsonian, Exidy Sorcerer Microcomputer\nhttps://www.americanhistory.si.edu/collections/object/nmah_334653\nSCP 로고: Aelanna, SCP Foundation\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n영상 각색·생성 이미지·자체 합성 음향: 본 프로젝트. 원작 기반 각색물은 CC BY-SA 3.0으로 제공됩니다.\n이미지: Codex 내장 이미지 생성. 음성: Microsoft Edge 온라인 음성 합성. 별도 유료 API·외부 영상 생성 서비스는 호출하지 않았습니다.\n\n#SCP #SCP079 #오래된인공지능 #미스터리 #쇼츠 #릴스\n"
(root/"exports/upload_text_01.txt").write_text(upload,encoding="utf-8")
catalog=(root.parent/"catalog_10.txt").read_text(encoding="utf-8")
marker="각 에피소드 exports/00_LATEST.html";a=catalog.index(marker)
catalog=catalog[:a]+"EP.09 SCP-079 오래된 인공지능 — "+length+" / 48개 서로 다른 컷 / 기계 음성·모니터 문자\nscp_079/exports/"+final+"\n\n"+catalog[a:]
(root.parent/"catalog_11.txt").write_text(catalog,encoding="utf-8")
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",17)
sheet=Image.new("RGB",(8*135,math.ceil(len(p["shots"])/8)*260),"#0b1013");draw=ImageDraw.Draw(sheet)
for i,shot in enumerate(p["shots"]):
    thumb=Image.open(root/shot["image"]).resize((135,240));x,y=(i%8)*135,(i//8)*260
    sheet.paste(thumb,(x,y));draw.text((x+4,y+240),str(shot["id"]).zfill(2)+" "+str(round(shot["start"],1)),font=font,fill="white")
sheet.save(root/".production/contact_sheet_01.jpg",quality=92)
print("EP09 완성본 안내 저장하는 단계 :: ",length,encoding["file_MB"],flush=True)
