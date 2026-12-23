from pathlib import Path
import subprocess,json,re
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_409'
w=ep/'work'
ex=ep/'exports'
ff=str(base/'.tools/bin/ffmpeg.exe')
fonts=Path('C:/Windows/Fonts')
black='NotoSansKR-VF.ttf'
s=2
plate=Image.new('RGBA',(1080*s,1920*s))
shade=Image.new('L',plate.size)
bars=ImageDraw.Draw(shade)
for y in range(755,1545):
    a=int(np.interp(y,[755,840,930,1020,1130,1240,1545],[0,55,94,176,207,148,0]))
    bars.line((0,s*y,1080*s,s*y),fill=a,width=s)
plate.putalpha(shade)
group=Image.new('RGBA',(826*s,436*s))
labels=[('SCP-409','consolab.ttf',37,6,765,36,0,'#e2edf1'),('전염성 수정',black,100,-4,765,138,900,'metal'),('CONTAGIOUS CRYSTAL','arialbd.ttf',22,6.3,762,178,0,'#dceef6'),('만지는 순간 ',black,79,-3,472,292,850,'#fafafa'),('온몸이',black,104,-5,759,292,900,'red'),('수정으로',black,109,-5,403,401,900,'red'),(' 변합니다',black,85,-4,743,401,850,'#fafafa')]
for line,name,sz,spacing,right,bottom,weight,paint in labels:
    font=ImageFont.truetype(str(fonts/name),sz*s)
    if weight:
        font.set_variation_by_axes([weight])
    width=sum(font.getlength(c) for c in line)+spacing*s*(len(line)-1)
    mask=Image.new('L',group.size)
    d=ImageDraw.Draw(mask)
    x=right*s-width
    for ch in line:
        d.text((round(x),bottom*s),ch,font=font,anchor='ls',fill=255)
        x+=font.getlength(ch)+spacing*s
    bbox=mask.getbbox()
    if paint in ['red','metal']:
        ink=Image.new('RGBA',group.size)
        stripe=ImageDraw.Draw(ink)
        colors=[[255,255,255],[197,220,237],[250,252,255],[159,191,206]] if paint=='metal' else [[255,104,85],[255,60,45],[246,50,39],[188,12,23]]
        for row in range(bbox[1],bbox[3]):
            pos=(row-bbox[1])/(bbox[3]-bbox[1])
            rgb=tuple(round(np.interp(pos,[0,.45,.49,1],c)) for c in zip(*colors))
            stripe.line((0,row,group.width,row),fill=rgb)
    else:
        ink=Image.new('RGBA',group.size,paint)
    ink.putalpha(mask)
    group.alpha_composite(ink)
d=ImageDraw.Draw(group)
d.line((295*s,24*s,535*s,24*s),fill='#b5ccdb',width=2)
d.line((299*s,200*s,765*s,200*s),fill='#8da7bb',width=2)
group=group.rotate(2.55,resample=Image.Resampling.BICUBIC,expand=True)
group=group.crop(group.getbbox())
group=group.resize((748*s,407*s),Image.Resampling.LANCZOS)
shade=Image.new('RGBA',group.size,(0,0,0,255))
shade.putalpha(group.getchannel('A').filter(ImageFilter.GaussianBlur(5*s)))
plate.alpha_composite(shade,(120*s,806*s))
plate.alpha_composite(group,(118*s,800*s))
plate.resize((1080,1920),Image.Resampling.LANCZOS).save(w/'title.png')
subprocess.run([ff,'-v','error','-y','-i',str(ep/'images/poster.png'),'-i',str(w/'title.png'),'-filter_complex',r"[0:v]split=2[main][depth];[depth]crop=930:513:4:1158,transpose=1,scale=1080:1920:flags=lanczos,setsar=1,gblur=sigma=4,eq=brightness=-0.025[deep];[main]scale=858:1528:flags=lanczos,setsar=1,format=rgba,geq=r=r(X\,Y):g=g(X\,Y):b=b(X\,Y):a='255*clip(min(min(X/42,(W-X)/(76+98*clip((Y-490)/290,0,1))),min(Y/111,(H-Y)/200)),0,1)'[mid];[deep][mid]overlay=76:82:format=rgb[art];[art][1:v]overlay=0:0:format=rgb,format=rgb24",'-frames:v','1',str(ex/'SCP409_thumbnail_01.png')],check=True)
card=Image.new('RGB',(1080*s,1920*s))
draw=ImageDraw.Draw(card)
for line,name,sz,space,y,color,weight in [
('SCP-409','arialbd.ttf',102,1,712,'white',0),('전염성 수정',black,60,2,810,'white',800),
('CONTAGIOUS CRYSTAL','arialbd.ttf',27,4.4,868,'#e0e4ea',0),('OBJECT CLASS: KETER','arialbd.ttf',36,2.1,970,'#c42b35',0),
('SECURE. CONTAIN. PROTECT.','arialbd.ttf',28,1.8,1110,'white',0),('확보. 격리. 보호.',black,36,3,1174,'white',630)]:
    font=ImageFont.truetype(str(fonts/name),sz*s)
    if weight:
        font.set_variation_by_axes([weight])
    length=sum(font.getlength(c) for c in line)+space*s*(len(line)-1)
    x=490*s-length/2
    for ch in line:
        draw.text((round(x),y*s),ch,fill=color,font=font,anchor='ls')
        x+=font.getlength(ch)+space*s
draw.line((305*s,1036*s,675*s,1036*s),fill='#666a71',width=s)
card.resize((1080,1920),Image.Resampling.LANCZOS).save(w/'type_end.png')
subprocess.run([ff,'-v','error','-y','-i',str(w/'type_end.png'),'-i',str(ep/'source/scp_logo_01.png'),'-filter_complex',"[1:v]format=rgba,scale=258:258:flags=lanczos,lutrgb=r='clip((val-31)*1.34,0,255)':g='clip((val-31)*1.34,0,255)':b='clip((val-31)*1.42,0,255)'[logo];[0:v][logo]overlay=361:333:format=rgb,format=rgb24",'-frames:v','1',str(w/'end.png')],check=True)
captions=[
(.33,2.96,1088,'만지면 온몸이\n수정으로 변합니다'),
(4.07,6.37,1090,'재단 관리 번호\nSCP409'),
(6.51,7.61,1115,'케테르 등급'),
(12.52,14.41,828,'접촉한 지\n세 시간이 지나면'),
(14.46,16.4,840,'결정화가\n시작됩니다'),
(17.54,19.19,828,'결정은\n피부뿐만 아니라'),
(19.33,21.26,1085,'몸속 장기까지\n뒤덮습니다'),
(30.28,31.71,1088,'완전히 결정화된\n신체는'),
(31.72,33.06,1128,'산산조각 납니다'),
(37.98,39.30,1088,'그리고 그 파편마저'),
(39.44,41.37,1088,'새로운 피해자를\n만들어 냅니다'),
(47.75,49.36,1089,'결정화의 영향을\n받지 않는'),
(49.37,51.14,1089,'유일한 물질은\n화강암입니다')]
sentences=json.loads((ep/'timeline/voice.json').read_text(encoding='utf8'))['sentences']
assert re.sub('[^가-힣A-Za-z0-9]','',''.join(row[3] for row in captions))==re.sub('[^가-힣A-Za-z0-9]','',''.join(i['text'] for i in sentences))
srt=''
ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Speech,Malgun Gothic,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,100,200,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for i,(a,b,y,line) in enumerate(captions,1):
    times=[]
    for t in [a,b]:
        cs=round(t*100)
        times.append((f'00:00:{cs//100:02},{cs%100:02}0',f'0:00:{cs//100:02}.{cs%100:02}'))
    assert re.fullmatch('[가-힣A-Za-z0-9 \n]+',line) and line.count('\n')<2
    srt+=str(i)+'\n'+times[0][0]+' --> '+times[1][0]+'\n'+line+'\n\n'
    ass+='Dialogue: 0,'+times[0][1]+','+times[1][1]+r',Speech,,0,0,0,,{\an5\pos(490,'+str(y)+r')}'+line.replace('\n',r'\N')+'\n'
(ex/'SCP409_subtitles_01.ass').write_text(ass,encoding='utf8')
(ex/'SCP409_subtitles_01.srt').write_text(srt,encoding='utf8')
(ep/'timeline/captions.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2),encoding='utf8')
for name,src in [('cover',ex/'SCP409_thumbnail_01.png'),('outro',w/'end.png')]:
    subprocess.run([ff,'-v','error','-y','-i',str(src),'-vf','scale=450:800','-frames:v','1',str(ep/'review'/f'{name}.png')],check=True)
print("자막과 엔딩 썸네일을 저장하는 단계 :: ",len(captions))
