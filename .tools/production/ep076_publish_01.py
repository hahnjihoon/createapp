import html
import json
import shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/"scp_document/scp_076"
p=json.loads((root/"project_01.json").read_text(encoding="utf-8"))
encoding=p["encoding"]["actual"]
seconds=round(p["duration_seconds"])
length=str(seconds//60)+"분 "+str(seconds%60)+"초"
final=Path(p["deliverables"]["final"]).name
style="body{margin:0;background:#0c1015;color:#edf1f3;font:16px/1.65 'Malgun Gothic',sans-serif}main{max-width:1050px;margin:auto;padding:32px 24px}h1{font-size:29px}h2{font-size:21px;color:#b9ccdb}a{color:#a8d4ff}p{color:#cad4dc}.box{padding:22px;background:#151e27;border:1px solid #2c3c49;border-radius:14px;margin:20px 0}.links{display:flex;flex-wrap:wrap;gap:12px}.links a{padding:9px 14px;background:#25394a;border-radius:7px;text-decoration:none}video{display:block;width:min(100%,360px);max-height:720px;background:black;margin:auto}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:16px}figure{margin:0;background:#151e27;border-radius:8px;overflow:hidden}figure img{width:100%;display:block}figcaption{padding:9px;font-size:13px}pre{white-space:pre-wrap;font:15px/1.8 'Malgun Gothic',sans-serif}.tag{color:#e3bd7e}small{color:#a4b3bd}"
header='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+style+'</style><main>'
guide=header+'<p class="tag">EP.08 · SCP-076 · 01</p><h1>아벨 — 죽일 수 없었던 적, 시간</h1><p>'+length+' · 1080 × 1920 · 9:16 · 30 FPS · '+str(encoding["file_MB"])+' MB</p><div class="box"><video controls preload="metadata" src="'+final+'"></video></div><div class="links"><a href="'+final+'">완성 영상 MP4</a><a href="audio_mix_01.mp3">효과음 포함 음성</a><a href="narration_01.mp3">나레이션·대사 음성</a><a href="subtitles_01.srt">자막 SRT</a><a href="video_only_01.mp4">음성 없는 영상</a></div><div class="box"><h2>음성</h2><audio controls preload="none" src="audio_mix_01.mp3"></audio><p>기존 남성 나레이터 음색·속도 유지. 대사 간 긴 무음 정리. 배경음은 이어지고, 마지막 석관이 닫힌 후에만 무음입니다.</p></div><div class="box"><p>일렁임·화면 왜곡·동작 보간 없이 연속 동작 프레임과 짧은 전환으로 구성했습니다. 자막은 아래에서 480px, 화면 위에서 1440px를 중심으로 배치했습니다.</p><p>동료 병사의 일생과 25년 뒤의 만남은 제공 대본에 따른 창작 재연입니다.</p></div><div class="links"><a href="../images/gallery_01.html">컷별 이미지</a><a href="../gifs/gallery_01.html">컷별 움짤</a><a href="../image_prompts_01.json">이미지 생성 프롬프트</a><a href="../narration_script_01.txt">음성 대본</a><a href="upload_text_01.txt">업로드 문구·출처</a></div></main></html>'
(root/"exports/00_LATEST.html").write_text(guide,encoding="utf-8")
(root/"exports/00_LATEST.txt").write_text(p["title"]+"\n"+p["subtitle"]+"\n\n완성본: "+final+"\n길이: "+length+"\n용량: "+str(encoding["file_MB"])+" MB\n1080×1920 / 9:16 / 30 FPS / H.264 / AAC 128kbps / VBR 2-Pass\n\n음성: audio_mix_01.mp3\n나레이션·대사: narration_01.mp3\n자막: subtitles_01.srt\n음성 없는 영상: video_only_01.mp4\n\n일렁임 효과 없음. 음성 길이에 맞춰 대사 공백 축소.\n전체 안내: 00_LATEST.html\n",encoding="utf-8")
for kind,field in [("images","image"),("gifs","gif")]:
    cards=[]
    for shot in p["shots"]:
        name=Path(shot[field]).name
        cards.append('<figure><a href="'+name+'"><img loading="lazy" src="'+name+'"></a><figcaption>'+str(shot["id"]).zfill(2)+' · '+shot["name"]+'<br>'+str(round(shot["start"],2))+'–'+str(round(shot["end"],2))+'초</figcaption></figure>')
    (root/kind/"gallery_01.html").write_text(header+'<h1>EP.08 · 컷별 '+('이미지' if kind=="images" else '움짤')+'</h1><p><a href="../exports/00_LATEST.html">완성본으로 돌아가기</a></p><div class="grid">'+''.join(cards)+'</div></main></html>',encoding="utf-8")
upload="SCP-076 | 죽음을 이긴 아벨이 이길 수 없었던 적\n\n죽음조차 가둘 수 없는 존재, 아벨.\n그가 다시 돌아온 사이 동료의 삶에는 25년이 흘렀습니다.\n그를 기다리던 적은 시간이었습니다.\n\nSCP-076 원문 설정을 바탕으로 한 창작 다큐멘터리입니다. 동료 병사의 가족과 25년 뒤 기록은 창작 재연입니다.\n\n원작: SCP-076 — Kain Pathos Crow / 개정 DrClef\nhttps://scp-wiki.wikidot.com/scp-076\n저자 정보: https://scp-wiki.wikidot.com/attribution-metadata\nSCP 로고: Aelanna, SCP Foundation\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n\n영상 각색·생성 이미지·자체 합성 음향: 본 프로젝트. 원작 기반 각색물은 CC BY-SA 3.0으로 제공됩니다.\n이미지: Codex 내장 이미지 생성. 음성: Microsoft Edge 온라인 음성 합성. 별도 유료 API·영상 생성 서비스는 호출하지 않았습니다.\n\n#SCP #SCP076 #아벨 #미스터리 #쇼츠 #릴스\n"
(root/"exports/upload_text_01.txt").write_text(upload,encoding="utf-8")
catalog=(root.parent/"catalog_09.txt").read_text(encoding="utf-8")
marker="각 에피소드 exports/00_LATEST.html"
a=catalog.index(marker)
catalog=catalog[:a]+"EP.08 SCP-076 아벨 — "+length+" / 37컷 / 일렁임 제거·대사 공백 축소\nscp_076/exports/"+final+"\n\n"+catalog[a:]
(root.parent/"catalog_10.txt").write_text(catalog,encoding="utf-8")
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",17)
sheet=Image.new("RGB",(7*150,6*287),"#0c1015")
draw=ImageDraw.Draw(sheet)
for i,shot in enumerate(p["shots"]):
    thumb=Image.open(root/shot["image"]).resize((150,267))
    x,y=(i%7)*150,(i//7)*287
    sheet.paste(thumb,(x,y));draw.text((x+4,y+267),str(shot["id"]).zfill(2)+" "+str(round(shot["start"],1)),font=font,fill="white")
sheet.save(root/".production/contact_sheet_01.jpg",quality=92)
print("EP08 완성본 안내 저장하는 단계 :: ",length,encoding["file_MB"],flush=True)
