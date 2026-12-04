import html
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18904'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]
ff = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
W, H = 3840, 2160
fonts = {size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size) for size in [40, 48, 52, 58, 64, 72, 80, 84, 96, 110, 128, 176, 224]}
if stage == 'sound':
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    recording = next(s for s in p['special_segments'] if s['type'] == 'recording')
    record = np.zeros((30 * sr, 2), dtype=np.float32)
    rng = np.random.default_rng(18904)
    for offset in range(30):
        t = np.arange(sr, dtype=np.float32) / sr + offset
        noise = rng.normal(0, .008, sr).astype(np.float32)
        record[offset * sr:(offset + 1) * sr, 0] += noise
        record[offset * sr:(offset + 1) * sr, 1] += noise * .9
        if offset < 11:
            metal = .011 * np.sin(t * 2 * np.pi * 113) * (.4 + .6 * np.sin(t * 7) ** 2)
            record[offset * sr:(offset + 1) * sr] += metal[:, None]
    for start in [2.4, 4.5, 6.3, 7.5, 9.3]:
        a, b = round(start * sr), round((start + .35) * sr)
        t = np.arange(b - a, dtype=np.float32) / sr
        knock = .08 * (np.sin(2 * np.pi * 144 * t) + .4 * np.sin(2 * np.pi * 311 * t)) * np.exp(-t * 19)
        record[a:b] += knock[:, None]
    for key, start, limit in [('daniel', 11.2, 15), ('ethan', 15.15, 19), ('owen', 26.15, 29)]:
        raw = subprocess.run([ff, '-v', 'error', '-i', str(root / 'audio' / (key + '_record_01.wav')), '-af', 'highpass=f=290,lowpass=f=3600', '-f', 's16le', '-ar', str(sr), '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
        voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
        a = round(start * sr); b = min(round(limit * sr), a + len(voice))
        record[a:b] += voice[:b-a, None] * .9
    for start, length, gain in [(19, .4, .23), (19.2, 6.8, .055), (29, 1, .038)]:
        a, b = round(start * sr), round((start + length) * sr)
        t = np.arange(b - a, dtype=np.float32) / sr
        noise = rng.normal(0, gain, b - a).astype(np.float32)
        noise = np.convolve(noise, np.ones(9) / 9, mode='same')
        envelope = np.exp(-t * 9) if length < 1 else np.minimum(1, t * 8) * np.minimum(1, (length - t) * 5)
        effect = noise * envelope
        record[a:b] += effect[:, None]
    with wave.open(str(root / 'audio/recording_01.wav'), 'wb') as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(sr); output.writeframes((np.clip(record, -.95, .95) * 32767).astype(np.int16).tobytes())
    effects = []
    for scene, line, flavor in [(1, 5, 'bell'), (1, 8, 'bell'), (5, 6, 'beep'), (5, 10, 'beep')]:
        c = next(c for c in captions if c['scene'] == scene and c['line'] == line)
        length = .8
        t = np.arange(round(length * sr), dtype=np.float32) / sr
        freq = 1480 if flavor == 'bell' else 1040
        tone = .025 * (np.sin(2 * np.pi * freq * t) + .4 * np.sin(2 * np.pi * freq * 2.41 * t)) * np.exp(-t * (6 if flavor == 'bell' else 3))
        effects.append((c['end'] - .12, tone))
        if flavor == 'bell':
            crash = rng.normal(0, .016, round(.5 * sr)).astype(np.float32) * np.exp(-np.arange(round(.5 * sr), dtype=np.float32) / sr * 10)
            effects.append((c['end'] + .12, crash))
    duration = p['duration_seconds']
    peak = 0
    with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as narration, wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(sr)
        for a in range(0, round(duration * sr), sr * 2):
            b = min(round(duration * sr), a + sr * 2)
            t = np.arange(a, b, dtype=np.float32) / sr
            spoken = np.frombuffer(narration.readframes(b-a), dtype=np.int16).astype(np.float32) / 32768
            score = (.006 * np.sin(2 * np.pi * 43.65 * t) + .004 * np.sin(2 * np.pi * 65.41 * t) + .0025 * np.sin(2 * np.pi * 87.31 * t)) * (.6 + .4 * np.sin(t * .16) ** 2)
            rain = rng.normal(0, .0012, b-a).astype(np.float32)
            if any(s['start'] <= t[0] < s['end'] and s['id'] in [7, 8, 9, 10, 11] for s in p['scenes']):
                rain *= 2.1
            active = np.abs(spoken) > .012
            score *= np.where(active, .5, 1)
            silence_music = (t >= recording['start']) & (t < recording['end'])
            for special in p['special_segments']:
                if special['type'] == 'pause':
                    silence_music |= (t >= special['start']) & (t < special['end'])
            score[silence_music] = 0
            bed = score + rain
            stereo = np.column_stack([spoken + bed, spoken + bed * .94])
            ra, rb = max(a, round(recording['start'] * sr)), min(b, round(recording['end'] * sr))
            if rb > ra:
                stereo[ra-a:rb-a] = record[ra-round(recording['start']*sr):rb-round(recording['start']*sr)]
            for start, effect in effects:
                ea, eb = max(a, round(start * sr)), min(b, round(start * sr) + len(effect))
                if eb > ea:
                    stereo[ea-a:eb-a] += effect[ea-round(start*sr):eb-round(start*sr), None]
            ending = t >= p['body_end']
            stereo[ending] = (.004 * np.sin(t[ending] * 2 * np.pi * 35) * np.exp(-(t[ending] - p['body_end']) / 5) + rain[ending])[:, None]
            peak = max(peak, float(np.max(np.abs(stereo))))
            output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/audio_mix_01.mp3')], check=True)
    print('FIELD FILES 30초 음성 기록과 음향 저장하는 단계 :: ', peak, flush=True)

if stage == 'plan':
    captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    plan = json.loads((root / 'prompts/shot_plan_01.json').read_text(encoding='utf-8'))
    shots = []
    for scene in p['scenes']:
        local = [s for s in plan['shots'] if s['scene'] == scene['id']]
        for index, shot in enumerate(local):
            first = next(c for c in captions if c['scene'] == scene['id'] and c['line'] == shot['line'])
            start = scene['start'] if index == 0 else first['start']
            if index + 1 < len(local):
                end = next(c['start'] for c in captions if c['scene'] == scene['id'] and c['line'] == local[index+1]['line'])
            else:
                end = scene['end'] + .12
            if scene['id'] == 1 and index == len(local) - 1:
                end = scene['end']
            shot.update({'start': round(start*30)/30, 'end': round(end*30)/30})
            shots.append(shot)
    shots[0]['start'] = 0
    opening = next(s for s in p['special_segments'] if s['type'] == 'opening')
    next_scene = p['scenes'][1]['start']
    opening_end = round((next_scene+1.6)*30)/30
    next(s for s in shots if s['name']=='field_office')['start']=opening_end
    shots.append({'scene': 0, 'name': 'opening', 'type': 'card', 'image': 'references/opening_card_01.png', 'start': round(opening['start']*30)/30, 'end': opening_end})
    shots.append({'scene': 15, 'name': 'ending', 'type': 'card', 'image': 'references/ending_card_01.png', 'start': p['body_end'], 'end': p['duration_seconds']})
    record = next(s for s in p['special_segments'] if s['type'] == 'recording')
    listening = next(s for s in shots if s['name'] == 'listening_record')
    finish = listening['end']
    listening['end'] = round((record['start']+10)*30)/30
    shots.append({'scene': 8, 'name': 'recording_analysis', 'type': 'diagram', 'description': 'record', 'image': 'images/recording_analysis_01.png', 'start': listening['end'], 'end': finish})
    shots.sort(key=lambda s:s['start'])
    for index,shot in enumerate(shots):
        shot['id'] = index
        shot['frames'] = round((shot['end']-shot['start'])*30)
    for shot in shots:
        if shot['type'] != 'diagram':
            continue
        image = Image.new('RGB', (W,H), '#0b141c'); d = ImageDraw.Draw(image)
        d.text((240,190), 'SCP: FIELD FILES  /  FI-18904', font=fonts[52], fill='#adbbc3')
        d.line((240,310,3600,310), fill='#314651', width=4)
        kind = shot['description']
        if kind == 'power':
            d.text((240,430), '전원과 기록 매체가 없는 재생', font=fonts[96], fill='white')
            for x, title, value, color in [(320,'전력 공급','배터리 없음','#d5bd84'),(1450,'기록 매체','테이프 없음','#d5bd84'),(2580,'음향 출력','재생 확인','#8dd4ac')]:
                d.rounded_rectangle((x,850,x+930,1410),radius=28,outline='#4b646f',width=5)
                d.text((x+465,1000),title,font=fonts[64],fill='#becdd3',anchor='mm')
                d.text((x+465,1220),value,font=fonts[80],fill=color,anchor='mm')
            d.text((240,1640),'관찰 결과: 기존 작동 원리로 설명되지 않음',font=fonts[64],fill='#d0dce1')
        elif kind == 'waveform':
            d.text((240,430),'FIELD TEST 001 · 정확히 480초',font=fonts[96],fill='white')
            for y,label,color in [(880,'예측 음향 · 재생 13:02:12','#d9bf82'),(1320,'실제 음향 · 발생 13:10:12','#92d3b4')]:
                d.text((280,y-150),label,font=fonts[64],fill=color)
                points=[]
                for x in range(350,3460,3):
                    local=(x-350)/3100
                    amp=125*math.sin(local*220)*math.exp(-((local-.55)*9)**2)
                    points.append((x,y+amp))
                d.line(points,fill=color,width=6)
            d.text((240,1660),'사전 재생 시각과 실제 발생 시각의 차이: 8분',font=fonts[64],fill='white')
        elif kind == 'branch':
            d.text((240,430),'현재의 행동이 달라지면 결과도 달라진다',font=fonts[96],fill='white')
            d.line((400,1100,1500,1100),fill='#afc5ce',width=12)
            d.line((1500,1100,2800,800),fill='#d7b878',width=12)
            d.line((1500,1100,2800,1420),fill='#8fd0aa',width=12)
            for xy in [(400,1100),(1500,1100),(2800,800),(2800,1420)]:
                x,y=xy;d.ellipse((x-22,y-22,x+22,y+22),fill='white')
            for xy,text,color in [((400,980),'미래 음향 재생','#c9d8df'),((1520,1000),'타이머 취소','#c9d8df'),((2800,680),'예측: 경보음','#d7b878'),((2800,1560),'실제: 경보 없음','#8fd0aa')]:
                d.text(xy,text,font=fonts[64],fill=color,anchor='mm')
        elif kind == 'risk':
            d.text((240,430),'지하 접근 · 확인 정보와 추정 정보',font=fonts[96],fill='white')
            d.rectangle((380,790,1380,1430),outline='#91b8c9',width=9)
            d.text((880,1100),'접근 통로',font=fonts[80],fill='white',anchor='mm')
            d.line((1380,790,1380,1430),fill='#d6b87d',width=22)
            d.rectangle((1600,790,3300,1430),outline='#d6b87d',width=6)
            d.text((2450,1050),'기계실 · 내부 침수 추정',font=fonts[72],fill='#d6b87d',anchor='mm')
            d.text((2450,1220),'도면 개념도 / 실제 치수 아님',font=fonts[48],fill='#9baeb6',anchor='mm')
            d.text((380,1590),'확인: 닫힌 철제문·누수·금속 진동',font=fonts[64],fill='#91b8c9')
            d.text((380,1720),'예측 사고 시각: 13:50:00–13:50:30',font=fonts[64],fill='#d6b87d')
        elif kind == 'radius':
            d.text((240,430),'SCP-18904 · 실험으로 확인된 범위',font=fonts[96],fill='white')
            d.ellipse((430,700,1480,1750),outline='#7eb6a5',width=8)
            d.rectangle((890,1150,1020,1360),fill='#9baab1')
            d.line((960,1240,1470,1240),fill='#d0bd87',width=7)
            d.text((1210,1120),'반경 5m',font=fonts[64],fill='white',anchor='mm')
            for y,label,value in [(850,'미래 음향 시차','+480 SECONDS'),(1120,'재생 시간','30 SECONDS'),(1390,'기록 기준','버튼을 누른 위치')]:
                d.text((1900,y),label,font=fonts[58],fill='#aabfc7')
                d.text((1900,y+95),value,font=fonts[80],fill='white')
        elif kind == 'record':
            d.text((240,430),'SCP-18904 · 미래 음성 기록',font=fonts[96],fill='white')
            d.text((240,590),'13:42 재생 → 예측 시각 13:50:00–13:50:30',font=fonts[64],fill='#d6bb82')
            with wave.open(str(root/'audio/recording_01.wav'),'rb') as file:
                samples=np.frombuffer(file.readframes(file.getnframes()),dtype=np.int16).reshape(-1,2).astype(np.float32).mean(axis=1)/32768
            bins=np.array_split(samples,1400)
            for index,section in enumerate(bins):
                x=280+index*2.3;amp=max(.005,float(np.max(np.abs(section))))*650
                d.line((x,1110-amp,x,1110+amp),fill='#a6d7ce',width=2)
            for x,label in [(280,'00:00'),(1300,'00:10'),(2370,'00:20'),(3420,'00:30')]:
                d.text((x,1480),label,font=fonts[48],fill='#9db2bc')
            d.text((240,1660),'빗물 · 금속 진동 · 문 파손 · 세 사람의 음성',font=fonts[64],fill='white')
        image.save(root / shot['image'])
    logo = Image.open(root/'references/scp_logo_01.png').convert('RGBA')
    for filename,opening_card in [('opening_card_01.png',True),('ending_card_01.png',False)]:
        card=Image.new('RGBA',(W,H),'black');d=ImageDraw.Draw(card)
        mark=ImageOps.contain(logo,(280,280),method=Image.Resampling.LANCZOS)
        card.alpha_composite(mark,(1920-mark.width//2,360))
        rows=[('SCP: FIELD FILES',820,128,'white'),('EPISODE 01',1010,64,'#c8d2d7'),('SCP-18904',1220,110,'white'),('8분 뒤의 목소리',1420,96,'white'),('EIGHT MINUTES AHEAD',1600,64,'#b8c5cc')] if opening_card else [('SCP-18904',820,128,'white'),('EIGHT MINUTES AHEAD',1040,80,'white'),('OBJECT CLASS : SAFE',1260,72,'#88cda4'),('기밀 기록 종료',1450,64,'white'),('SECURE. CONTAIN. PROTECT.',1630,64,'white'),('확보. 격리. 보호.',1770,64,'white')]
        for text,y,size,color in rows:
            d.text((1920,y),text,font=fonts[size],fill=color,anchor='mm')
        card.convert('RGB').save(root/'references'/filename)
    p['shots']=shots
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FIELD FILES 장면과 실험 자료 배치하는 단계 :: ',len(shots),p['duration_seconds'],flush=True)

if stage == 'thumbnail':
    image=ImageOps.fit(Image.open(root/'references/thumbnail_background_01.png').convert('RGBA'),(W,H),method=Image.Resampling.LANCZOS)
    mark=ImageOps.contain(Image.open(root/'references/scp_logo_01.png').convert('RGBA'),(128,128),method=Image.Resampling.LANCZOS)
    image.alpha_composite(mark,(240,190));d=ImageDraw.Draw(image)
    for xy,text,size,color in [((420,215),'SCP: FIELD FILES · EP.01',64,'#e9eef0'),((240,470),'SCP-18904',110,'white'),((240,720),'8분 뒤의',176,'white'),((240,1000),'목소리',224,'#e5c078'),((245,1370),'아직 일어나지 않은 사건의 기록',58,'#d8d9d2'),((245,1540),'OBJECT CLASS : SAFE',52,'#8ed0a6')]:
        d.text(xy,text,font=fonts[size],fill=color,stroke_width=5,stroke_fill='#080b0e')
    image.convert('RGB').save(root/p['deliverables']['thumbnail'],optimize=True)
    print('FIELD FILES 가로형 썸네일 저장하는 단계 :: ',root/p['deliverables']['thumbnail'],flush=True)

if stage in ['prepare', 'render']:
    captions=json.loads((root/'.production/captions_01.json').read_text(encoding='utf-8'))
    events=[];srt=[]
    for c in captions:
        rows=[];row=''
        for word in c['text'].split():
            candidate=(row+' '+word).strip()
            if row and fonts[84].getlength(candidate)>3060:
                rows.append(row);row=word
            else:
                row=candidate
        if row:rows.append(row)
        groups=[rows[i:i+2] for i in range(0,len(rows),2)]
        weights=[len(''.join(g)) for g in groups];cursor=c['start']
        for group,weight in zip(groups,weights):
            end=cursor+(c['end']-c['start'])*weight/sum(weights)
            events.append((cursor,end,'Caption',r'{\pos(1920,1940)}'+r'\N'.join(group)))
            stamps=[]
            for seconds in [cursor,end]:
                value=round(seconds*1000);h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
                stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
            srt.append(str(len(srt)+1)+'\n'+stamps[0]+' --> '+stamps[1]+'\n'+'\n'.join(group)+'\n')
            cursor=end
    for scene in p['scenes']:
        header_start=scene['start']+.1
        if scene['id']==2:
            header_start=next(s['end'] for s in p['shots'] if s['name']=='opening')+.1
        events.append((header_start,min(scene['end'],header_start+4),'Header',r'{\pos(240,175)}'+str(scene['id']).zfill(2)+'  |  '+scene['title']))
    for shot in p['shots']:
        name=shot['name'];text=''
        if name=='first_event':text='발견 당시 기록 · 8분 경과'
        elif name=='agent_identity':text=r'ETHAN COLE · FA-027\NFIELD AGENT / LEVEL 2'
        elif name=='empty_compartments':text='배터리 없음 · 카세트테이프 없음'
        elif name=='timer_setup':text=r'FIELD TEST 001\N시작 13:02:00 · 타이머 08:12 설정'
        elif name=='timer_future':text='재생 12초 후 · 실제 경보까지 8분'
        elif name=='actual_timer':text='실제 발생 13:10:12'
        elif name=='cancel_timer':text='FIELD TEST 002 · 예정된 타이머 취소'
        elif name=='watch_and_play':text='재생 시각 13:42:00'
        elif name=='unopened_deadline':text='13:50:00–13:50:30 · 출입문 개방 없음'
        elif name=='owen_rescued':text='13:53 · 민간인 생존 확인'
        elif name=='lost_property_ledger':text=r'분실물 등록 1998년 11월 14일\N소유자 · 연락처 기록 없음'
        elif name=='secure_storage':text='SCP-18904 · SAFE · CONTAINED'
        elif name=='night_report':text=r'FI-18904 · CLOSED\N민간인 구조 1명 · 사망자 없음'
        elif name=='next_case':text=r'NEW INCIDENT DETECTED\NPENDING INVESTIGATION'
        if text:events.append((shot['start']+.2,min(shot['end']-.1,shot['start']+8),'Fact',r'{\pos(260,1580)}'+text.replace('\n',r'\N')))
    record=next(s for s in p['special_segments'] if s['type']=='recording')
    for start,end,text in [(0,11,'빗물과 금속 진동음'),(11,15,'다니엘: “오웬!”'),(15,19,'에단: “문 열지 마십시오!”'),(19,26,'금속 구조물 파손 · 물이 쏟아지는 소리'),(26,29,'오웬: “살려주세요!”'),(29,30,'전자 잡음 · 재생 종료')]:
        events.append((record['start']+start,record['start']+end,'Caption',r'{\pos(1920,1940)}'+text))
    srt=[]
    for start,end,style,text in sorted(events):
        if style!='Caption':
            continue
        clean=re.sub(r'\{[^}]*\}','',text).replace(r'\N','\n')
        stamps=[]
        for seconds in [start,end]:
            value=round(seconds*1000);h,value=divmod(value,3600000);m,value=divmod(value,60000);sec,ms=divmod(value,1000)
            stamps.append(f'{h:02d}:{m:02d}:{sec:02d},{ms:03d}')
        srt.append(str(len(srt)+1)+'\n'+stamps[0]+' --> '+stamps[1]+'\n'+clean+'\n')
    ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 3840
PlayResY: 2160
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Malgun Gothic,84,&H00FFFFFF,&H000000FF,&H00040404,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,5,300,300,100,1
Style: Header,Malgun Gothic,58,&H00D9E5E8,&H000000FF,&H00060606,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,240,240,180,1
Style: Fact,Malgun Gothic,52,&H00AFD5D8,&H000000FF,&H00060606,&HA0000000,-1,0,0,0,100,100,0,0,3,3,1,7,260,260,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for start,end,style,text in sorted(events):
        stamps=[]
        for seconds in [start,end]:
            value=round(seconds*100);h,value=divmod(value,360000);m,value=divmod(value,6000);sec,cs=divmod(value,100)
            stamps.append(f'{h}:{m:02d}:{sec:02d}.{cs:02d}')
        ass+='Dialogue: 1,'+stamps[0]+','+stamps[1]+','+style+',,0,0,0,,'+text+'\n'
    (root/'.production/captions_01.ass').write_text(ass,encoding='utf-8')
    (root/'exports/subtitles_01.srt').write_text('\n'.join(srt),encoding='utf-8')
    concat=['ffconcat version 1.0']
    frames=root/'.production/frames';frames.mkdir(exist_ok=True)
    for shot in p['shots']:
        source=root/shot['image']
        if not source.exists():raise RuntimeError('장면 이미지 누락: '+str(source))
        target=frames/('%03d.png'%shot['id'])
        if not target.exists() or target.stat().st_mtime<source.stat().st_mtime:
            image=ImageOps.fit(Image.open(source).convert('RGB'),(W,H),method=Image.Resampling.LANCZOS)
            image.save(target,compress_level=2)
        concat.extend(["file '"+target.as_posix()+"'",'option framerate 30','duration %.9f'%(shot['frames']/30)])
    concat.extend(["file '"+target.as_posix()+"'",'option framerate 30'])
    (root/'.production/images_01.ffconcat').write_text('\n'.join(concat)+'\n',encoding='utf-8')
    if stage=='prepare':
        print('FIELD FILES 자막과 4K 화면 준비하는 단계 :: ',len(p['shots']),flush=True)
        sys.exit(0)
    final=root/p['deliverables']['final']
    command=[ff,'-y','-v','error','-f','concat','-safe','0','-i',str(root/'.production/images_01.ffconcat'),'-i',str(root/'audio/mix_01.wav'),'-vf','fps=30,setsar=1,ass=.production/captions_01.ass','-t',str(p['duration_seconds']),'-r','30','-fps_mode','cfr','-c:v','libx264','-preset','fast','-tune','stillimage','-crf','20','-profile:v','high','-level:v','5.1','-pix_fmt','yuv420p','-g','120','-threads','10','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(final)]
    command[-1:-1]=['-progress',str(root/'.production/render_progress_01.txt'),'-stats_period','1']
    print('FIELD FILES 4K 장편 인코딩하는 단계 :: ',p['duration_seconds'],len(p['shots']),final,flush=True)
    subprocess.run(command,cwd=root,check=True)
    p['encoding']['actual_bytes']=final.stat().st_size
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FIELD FILES 완성 영상 저장하는 단계 :: ',final.stat().st_size,flush=True)

if stage == 'publish':
    video=root/p['deliverables']['final'];thumbnail=root/p['deliverables']['thumbnail']
    duration=p['duration_seconds'];length=f'{int(duration//60)}분 {duration%60:.2f}초'
    size=f'{video.stat().st_size/1000000:.2f} MB'
    title=p['title']+' — '+p['subtitle']
    style="body{margin:0;background:#0c151d;color:#e9eef0;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#b9d9df}video,.cover{width:100%;height:auto}.box{background:#172833;padding:20px;margin:24px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:15px}figure{margin:0}figure img{width:100%}figcaption{font-size:14px}"
    header='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+style+'</style></head><body><main>'
    body=header+'<h1>'+html.escape(title)+'</h1><p>'+length+' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · '+size+'</p><video controls preload="metadata" poster="'+thumbnail.name+'" src="'+video.name+'"></video><p><a href="'+video.name+'" download>완성 영상 MP4</a> · <a href="'+thumbnail.name+'" download>가로형 썸네일 PNG</a> · <a href="subtitles_01.srt">한국어 자막 SRT</a> · <a href="narration_01.mp3">나레이션</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a></p><a href="'+thumbnail.name+'"><img class="cover" src="'+thumbnail.name+'"></a>'
    body+='<div class="box">주인님 후속 지시에 따라 일렁임·워핑·줌·떨림 없이 서로 다른 정지 장면을 전환하는 방식으로 제작했습니다. 실사풍 생성 이미지를 사용한 창작 다큐멘터리이며 실제 사건 기록이나 실제 촬영 영상이 아닙니다. 원문 해설 205문장과 EP29의 목소리·속도를 유지하고, 20분 20초를 채우기 위한 공백을 추가하지 않았습니다.</div>'
    body+='<div class="box">일반 나레이션 사이의 간격은 2초 미만으로 배치했습니다. 원문에 지정된 30초 미래 음성 기록과 15초 공통 엔딩은 유지했습니다. 음성 기록 중에만 세 사람의 대사를 사용하며, 화면 인물이 대사를 말하는 장면은 넣지 않았습니다. 4K 출력이며 원본 생성 이미지는 각 이미지의 생성 해상도를 사용합니다.</div>'
    body+='<p><a href="../images/gallery_01.html">모든 장면</a> · <a href="../prompts/image_prompts_01.json">이미지 생성 프롬프트</a> · <a href="../references/ETHAN_COLE_FA027_profile_01.txt">영구 고정 주인공 설정</a> · <a href="../references/character_master_01.png">주인공 기준 이미지</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">나레이션 원문</a></p></main></body></html>'
    (root/'exports/00_LATEST.html').write_text(body,encoding='utf-8')
    cards=[]
    for shot in p['shots']:
        if 1<=shot['scene']<=14:
            name=Path(shot['image']).name
            cards.append('<figure><a href="'+name+'"><img src="'+name+'" loading="lazy"></a><figcaption>'+str(shot['scene']).zfill(2)+' · '+html.escape(shot['name'])+'</figcaption></figure>')
    (root/'images/gallery_01.html').write_text(header+'<h1>FIELD FILES EP.01 장면</h1><div class="grid">'+''.join(cards)+'</div></main></body></html>',encoding='utf-8')
    credits='SCP: FIELD FILES EP.01 — SCP-18904\n8분 뒤의 목소리 / EIGHT MINUTES AHEAD\n\nSCP 세계관을 바탕으로 한 주인님 제공 창작 대본의 비공식 영상입니다. 공식 SCP 항목이나 실제 사건 기록으로 소개하지 않습니다.\n대본·원작 인물 설정: 주인님\n장면 이미지·썸네일 배경: 내장 image_gen\n자료 그래픽·정확한 문구·자막·음향·편집: 자체 제작\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\nSCP Foundation 및 원본 로고: https://scp-wiki.wikidot.com/\n로고: Aelanna·far2 / CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n영상의 SCP 세계관 파생 요소는 동일 라이선스로 제공합니다.\n'
    (root/'credits_01.txt').write_text(credits,encoding='utf-8')
    (root/'exports/upload_text_01.txt').write_text(title+'\n아직 일어나지 않은 사건의 기록\n\n배터리도 테이프도 없는 녹음기. 정확히 8분 뒤의 소리가 재생되기 시작했다.\n\n'+credits+'\n#SCP #FIELD_FILES #SCP18904 #기밀다큐멘터리\n',encoding='utf-8')
    (root/'exports/00_LATEST.txt').write_text(title+'\n'+length+' · '+size+'\n영상: '+video.name+'\n썸네일: '+thumbnail.name+'\n안내: 00_LATEST.html\n',encoding='utf-8')
    print('FIELD FILES 전체 파일 안내 저장하는 단계 :: ',length,size,flush=True)
