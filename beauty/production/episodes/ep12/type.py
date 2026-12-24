from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, subprocess

base = Path(__file__).resolve().parents[4]
ep = base/'beauty/shorts/ep12'
export = ep/'exports'
ff = str(base/'.tools/bin/ffmpeg.exe')
caps = json.loads((ep/'timeline/captions.json').read_text(encoding='utf-8'))
face = 'C:/Windows/Fonts/NotoSansKR-VF.ttf'
srt, notes = [], []
for i, cue in enumerate(caps):
    a,b,step,lines,focus = cue[:5]
    pair = len(cue)>5
    layer = Image.new('RGBA',(2160,1240))
    d = ImageDraw.Draw(layer)
    rose = '#ffb9d2'
    wine = '#421327'
    ink = (31,12,25,219)
    if pair:
        font=ImageFont.truetype(face,124)
        font.set_variation_by_axes([850])
        for j,word in enumerate(lines):
            x,y = (644 if j==0 else 1410),818
            d.rounded_rectangle((x-300,y-106,x+300,y+106),radius=32,fill=ink if j==0 else '#ffd1df')
            l,t,r,bottom = d.textbbox((0,0),word,font=font)
            d.text((x-(l+r)/2,y-(t+bottom)/2),word,fill='white' if j==0 else wine,font=font)
    else:
        size=88 if i==0 else (73 if step and len(lines)>1 else 78)
        while size>58:
            font=ImageFont.truetype(face,size*2)
            font.set_variation_by_axes([870])
            width=max(d.textlength(line,font=font) for line in lines)
            if width<=1380: break
            size-=1
        w = int(width/2)+36
        x=min(1050,1716-w)
        top=(680 if step else 594) if len(lines)>1 else (686 if step else 650)
        height=2*(size+8)*len(lines)+62
        d.rounded_rectangle((x-w,top,x+w,top+height),radius=34,fill=ink)
        if step:
            d.rounded_rectangle((x-198,584,x+198,706),radius=54,fill='#ffd0dd')
            lab=ImageFont.truetype(face,80)
            lab.set_variation_by_axes([900])
            label='STEP '+str(step)
            l,t,r,bottom=d.textbbox((0,0),label,font=lab)
            d.text((x-(l+r)/2,644-(t+bottom)/2),label,font=lab,fill=wine)
        for j,line in enumerate(lines):
            y=top+height/2+(2*j-len(lines)+1)*(size+8)
            if step: y+=6
            l,t,r,bottom=d.textbbox((0,0),line,font=font)
            ox=x-(l+r)/2
            oy=y-(t+bottom)/2
            d.text((ox,oy),line,font=font,fill='white')
            if focus[j]:
                before=line.split(focus[j],1)[0]
                d.text((ox+d.textlength(before,font=font),oy),focus[j],font=font,fill=rose)
    overlay=layer.resize((1080,620),Image.Resampling.LANCZOS)
    box=overlay.getbbox()
    assert box[0]>=90 and box[2]<=864 and box[1]>=288 and box[3]<=540, box
    overlay.save(ep/f'work/type_{i:02}.png')
    notes.append(dict(frames=[a,b],box=box,text=lines,step=step))
    stamps=[]
    for tick in (a,b):
        sec,ms=divmod(round(tick*1000/30),1000)
        stamps.append(f'00:00:{sec:02},{ms:03}')
    body=('STEP '+str(step)+'\n' if step else '')+('      ' if pair else '\n').join(lines)
    srt.append(str(i+1)+'\n'+' --> '.join(stamps)+'\n'+body+'\n')
(export/'beauty_ep12_01.srt').write_text('\n'.join(srt),encoding='utf-8')
(ep/'timeline/typography.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False),encoding='utf-8')
print("자막 안전영역을 확인하는 단계 :: ",[v['box'] for v in notes])
title=Image.new('RGBA',(2160,3840))
d=ImageDraw.Draw(title)
for j,line in enumerate(['기미 잡티 주근깨','깔끔하게 커버하는 법']):
    size=137 if j==0 else 105
    while size>90:
        font=ImageFont.truetype(face,size*2)
        font.set_variation_by_axes([950 if j==0 else 880])
        l,t,r,bottom=d.textbbox((0,0),line,font=font)
        if r-l<=1850:break
        size-=1
    x=1080-(l+r)/2
    y=(2780 if j==0 else 3084)-(t+bottom)/2
    if j==0:
        d.text((x,y+6),line,font=font,fill='#ffedf2',stroke_width=9,stroke_fill='#fff6f6')
        d.text((x,y),line,font=font,fill='#58142f')
    else:
        d.rounded_rectangle((x+l-54,y+t-39,x+r+54,y+bottom+42),radius=22,fill='#8c254b')
        d.text((x,y),line,font=font,fill='#fffaf8')
        d.text((x,y),'깔끔하게',font=font,fill='#ffcdf1')
title.resize((1080,1920),Image.Resampling.LANCZOS).save(ep/'work/cover_type.png')
subprocess.run([ff,'-v','error','-y','-i','images/poster.png','-i','work/cover_type.png','-filter_complex',
    '[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1[photo];[photo][1:v]overlay=format=rgb,format=rgb24',
    '-frames:v','1','exports/beauty_ep12_thumbnail_01.png'],cwd=ep,check=True)
