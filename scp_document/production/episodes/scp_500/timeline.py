from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import json,re,subprocess
base=Path(__file__).resolve().parents[4]
ep=base/'scp_document/shorts/scp_500'
out=ep/'audio'
source=out/'voice_02'
ex=ep/'exports'
ff=str(base/'.tools/bin/ffmpeg.exe')
units=json.loads((source/'generation.json').read_text(encoding='utf8'))['unit_positions']
timing=json.loads((source/'timing.json').read_text(encoding='utf8'))
voice,sr=sf.read(source/'narration_prepared.wav',always_2d=True)
final=np.zeros((60*sr,2))
assert len(voice)==units[-1]['last_sample'] and sr==24000
parts=[(1,0,2.07,0),(1,2.07,6.02,3.32),(1,6.02,None,7.32),(2,0,4.51,12.56),(2,4.51,None,19.02),(3,0,4.31,32.71),(3,4.31,None,38.57),(4,0,3.39,45.01),(4,3.39,None,49.91)]
cursor=0
last=0
records=[]
for i,(n,st,en,at) in enumerate(parts):
    unit=next(x for x in units if x['unit']==n)
    first=unit['first_sample']+round(st*sr)
    end=unit['last_sample'] if en is None else unit['first_sample']+round(en*sr)
    if st>0:
        raw,_=sf.read(source/('unit_%03d.wav'%n))
        around=raw[round(st*sr)-1800:round(st*sr)+1800]
        assert np.sqrt(np.mean(around**2))<10**(-48/20)
    a=round(at*sr)
    assert a>=last and first>=cursor and a-last>=first-cursor
    final[a-(first-cursor):a+end-first]=voice[cursor:end]
    assert np.array_equal(final[a:a+end-first],voice[first:end])
    cursor=end
    last=a+end-first
    sent=timing['sentences'][i]
    shift=at-first/sr-timing['audio_timeline_offset_seconds']
    for k in ('character_starts','character_ends'):
        sent[k]=[round(t+shift,4) for t in sent[k]]
    levels=np.sqrt(np.mean(voice[first:end].reshape(-1,120,2)**2,axis=(1,2)))
    on=np.flatnonzero(levels>10**(-45/20))
    sent.update(start=round(at+on[0]*.005,3),end=round(at+(on[-1]+1)*.005,3))
    records.append(dict(unit=n,source_first_sample=first,source_last_sample_exclusive=end,placed_at=at,all_samples_preserved=True))
assert cursor==len(voice)
(ep/'timeline/voice.json').write_text(json.dumps({'sentences':timing['sentences'],'units':records,'tempo':1.0,'sample_rate':sr,'original_seconds':len(voice)/sr},ensure_ascii=False,indent=2),encoding='utf8')
sf.write(out/'voice_timeline.wav',signal.resample_poly(final,2,1,axis=0),48000,subtype='PCM_24')
subprocess.run([ff,'-loglevel','error','-y','-i',str(out/'voice_timeline.wav'),'-c:a','libmp3lame','-b:a','192k',str(ex/'SCP500_narration_01.mp3')],check=True)
print('발화 경계를 확인하는 단계 :: ',[(s['start'],s['end']) for s in timing['sentences']])
captions=[
(.08,2.04,820,'이 약은 불치병도\n고칩니다'),
(3.53,5.88,547,'재단 관리 번호\nSCP500'),
(6.09,7.06,547,'만병통치약'),
(7.49,8.61,420,'단 한 알로 질병을'),
(8.62,10.23,420,'두 시간 이내에\n치료합니다'),
(12.45,14.99,1094,'전염성 수정은\n감염 부위를 절단해도'),
(15.18,16.97,1094,'결정화가\n멈추지 않습니다'),
(19.27,21.94,1075,'재단은 심하게 결정화된\n실험 대상자에게'),
(22.13,23.75,1100,'이 알약을\n투여했습니다'),
(33.12,34.58,904,'투약 후 아홉째 날'),
(34.73,36.87,1080,'결정화가 완전히\n사라졌습니다'),
(38.87,39.98,1090,'남아 있던 통증도'),
(39.99,41.72,1090,'십삼 일 만에\n사라졌습니다'),
(45.34,46.76,883,'하지만 약의 성분을'),
(46.77,48.36,883,'합성하는 데는\n실패했습니다'),
(50.14,51.65,406,'기록상 남은 원본은'),
(51.72,53.36,406,'마흔일곱 알뿐입니다')]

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
(ex/'SCP500_subtitles_01.ass').write_text(ass,encoding='utf8')
(ex/'SCP500_subtitles_01.srt').write_text(srt,encoding='utf8')
(ep/'timeline/captions.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2),encoding='utf8')
