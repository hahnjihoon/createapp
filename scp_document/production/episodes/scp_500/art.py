from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import subprocess
import numpy as np

base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_500'
w=ep/'work'
ex=ep/'exports'
ff=str(base/'.tools/bin/ffmpeg.exe')
fonts=Path('C:/Windows/Fonts')
black='NotoSansKR-VF.ttf'
s=2
plate=Image.new('RGBA',(1080*s,1920*s))
shade=Image.new('L',plate.size)
bars=ImageDraw.Draw(shade)
for y in range(712,1450):
    a=int(np.interp(y,[712,763,855,927,962,1090,1230,1450],[0,28,86,63,163,192,128,0]))
    bars.line((0,s*y,1080*s,s*y),fill=a,width=s)
for y in range(720,948):
    a=int(np.interp(y,[720,767,825,877,948],[0,50,112,88,63]))
    bars.line((0,s*y,366*s,s*y),fill=a,width=s)
    bars.line((601*s,s*y,1080*s,s*y),fill=a,width=s)
plate.putalpha(shade.filter(ImageFilter.GaussianBlur(12*s)))
layer=Image.new('RGBA',plate.size)
d=ImageDraw.Draw(layer)
for left,right,y in [(131,352,783),(615,855,783),(131,352,850),(615,855,850),(131,211,1096),(730,853,1096)]:
    d.line((left*s,y*s,right*s,y*s),fill='#91afc4',width=s)
    for x in (left,right):
        d.line((x*s,(y-3)*s,x*s,(y+3)*s),fill='#e3f5ff',width=2*s)
for x in [147,633]:
    for j in range(42):
        d.line(((x+4.6*j)*s,856*s,(x+4.6*j)*s,(866 if j%5==0 else 861)*s),fill='#9ab9c9',width=s)
for line,name,sz,spacing,mid,y,weight,paint in [
('SCP-500','consolab.ttf',43,3.5,242,816,0,'#f5faff'),
('PANACEA','BASKVILL.TTF',37,7.2,735,816,0,'#f5faff'),
('만병통치약',black,134,1,488,997,920,'ivory'),
('모든 질병을 치료하는',black,49,2,471,1095,690,'#f4f6f7'),
('단 하나의 알약','NotoSerifKR-VF.ttf',81,-1,507,1165,900,'platinum')]:
    font=ImageFont.truetype(str(fonts/name),sz*s)
    if weight: font.set_variation_by_axes([weight])
    width=sum(font.getlength(c) for c in line)+spacing*s*(len(line)-1)
    mask=Image.new('L',layer.size)
    draw=ImageDraw.Draw(mask)
    x=mid*s-width/2
    for ch in line:
        draw.text((round(x),y*s),ch,font=font,anchor='lm',fill=255)
        x+=font.getlength(ch)+spacing*s
    bbox=mask.getbbox()
    dy=y*s-(bbox[1]+bbox[3])//2
    mask=mask.transform(mask.size,Image.Transform.AFFINE,(1,0,0,0,1,-dy))
    bbox=mask.getbbox()
    print("썸네일 글자 영역을 확인하는 단계 :: ",line,[v//s for v in bbox])
    if paint in ['ivory','platinum']:
        ink=Image.new('RGBA',layer.size)
        stripe=ImageDraw.Draw(ink)
        colors=[[255,255,255],[255,251,239],[249,245,235],[221,214,206]] if paint=='ivory' else [[245,252,255],[192,207,217],[254,255,255],[173,194,211]]
        for row in range(bbox[1],bbox[3]):
            pos=(row-bbox[1])/(bbox[3]-bbox[1])
            rgb=tuple(round(np.interp(pos,[0,.405,.54,1],c)) for c in zip(*colors))
            stripe.line((0,row,layer.width,row),fill=rgb)
    else:
        ink=Image.new('RGBA',layer.size,paint)
    ink.putalpha(mask)
    layer.alpha_composite(ink)
assert all(a>=b*s for a,b in zip(layer.getbbox()[:2],(100,300))) and all(a<=b*s for a,b in zip(layer.getbbox()[2:],(880,1220)))
shadow=Image.new('RGBA',layer.size,'#00050d')
shadow.putalpha(layer.getchannel('A').filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(s*3)))
plate.alpha_composite(shadow,(s*2,s*4))
plate.alpha_composite(layer)
plate.resize((1080,1920),Image.Resampling.LANCZOS).save(w/'title.png')
filt=r"[0:v]split=2[src][under];[under]scale=1080:1920:flags=lanczos,setsar=1,split=2[wall][hall];[wall]gblur=sigma=46,eq=brightness=-0.22:saturation=0.6[bg];[src]scale=778:-2:flags=lanczos,setsar=1,format=rgba,geq=r=r(X\,Y):g=g(X\,Y):b=b(X\,Y):a='255*clip(min(min(X/82,(W-X)/65),min(Y/156,(H-Y-360)/152)),0,1)'[mid];[bg][mid]overlay=102:156:format=rgb[mix];[hall]format=rgba,geq=r=r(X\,Y):g=g(X\,Y):b=b(X\,Y):a='255*clip((Y-1120)/197,0,1)'[tail];[mix][tail]overlay=0:0:format=rgb[main];[main][1:v]overlay=0:0:format=rgb,format=rgb24"
subprocess.run([ff,'-v','error','-y','-i',str(ep/'images/poster.png'),'-i',str(w/'title.png'),'-filter_complex',filt,'-frames:v','1',str(ex/'SCP500_thumbnail_01.png')],check=True)
card=Image.new('RGB',(1080*s,1920*s))
draw=ImageDraw.Draw(card)
for line,name,sz,space,y,color,weight in [
('SCP-500','arialbd.ttf',102,1,712,'white',0),('만병통치약',black,60,2,810,'white',800),
('PANACEA','arialbd.ttf',32,8.5,868,'#e0e4ea',0),('OBJECT CLASS: SAFE','arialbd.ttf',36,2.1,970,'#127745',0),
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
for name,src in [('cover',ex/'SCP500_thumbnail_01.png'),('outro',w/'end.png')]:
    subprocess.run([ff,'-v','error','-y','-i',str(src),'-vf','scale=450:800','-frames:v','1',str(ep/'review'/f'{name}.png')],check=True)
