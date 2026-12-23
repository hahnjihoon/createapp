import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
FF = str(BASE / '.tools/bin/ffmpeg.exe')
WORK = EPISODE / 'work/long03'
OUT = EPISODE / 'audio/long03'
OUT.mkdir(exist_ok=True)
t = json.loads((EPISODE / 'timeline/timeline_03.json').read_text(encoding='utf-8'))
rate = 48000
count = t['total_frames'] * 1600
voice, old_rate = sf.read(t['voice'], dtype='float32', always_2d=True)
assert old_rate == 24000
voice = signal.resample_poly(voice, 2, 1, axis=0).astype(np.float32)
assert len(voice) == count
music, effects = np.zeros((count, 2), np.float32), np.zeros((count, 2), np.float32)
scene_index = {r['scene']: r for r in t['scenes']}
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))
music_records, events, piano_records = [], [], []
sec={r['scene']:r['first']/30 for r in t['scenes']}
ext=next(q for q in t['shots'] if q['asset_id']=='scene_12_04')
ext_dur=(ext['last']-ext['first'])/30
ext_time=ext['first']/30+(4.8-(ext['source_motion']['trim_end']-4.70833333))*max(1,ext_dur/4.70833333)
quiet_start=round((ext_time+.22)*rate)
quiet_end=round((ext_time+2.02)*rate)
for a,b,title,offset,target in [
    (0,12,'Long Note Two',186,-37),
    (sec[2]-18,sec[2],'Long Note Two',252,-34),
    (sec[3]+11,sec[4]+4,'Long Note Two',333,-36),
    (sec[5]-19,sec[6]+2,'Clean Soul',16,-35),
    (sec[6]+30,sec[7]+8,'Clean Soul',152,-35),
    (sec[7]+20,sec[8]-4,'Blue Feather',31,-35),
    (sec[8]+35,sec[10]-2,'Blue Feather',120,-34),
    (ext_time+2.12,sec[13]+4,'Almost in F',370,-36),
    (sec[14]-12,1181,'Almost in F',530,-34)]:
    first,last=round(a*rate),round(b*rate)
    track = next(r for r in credits if r['title'] == title)
    source = EPISODE / track['file']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == track['sha256']
    result = subprocess.run([FF, '-nostdin', '-v', 'error', '-ss', str(offset), '-i', str(source),
        '-t', str((last - first) / rate + .1), '-ar', str(rate), '-ac', '2', '-f', 'f32le', 'pipe:1'],
        capture_output=True, check=True)
    values = np.frombuffer(result.stdout, '<f4').reshape(-1, 2)[:last - first].copy()
    assert len(values) == last - first
    values *= 10 ** ((target - float(track['measurement']['input_i'])) / 20)
    fade = min(round(1.7 * rate), len(values) // 3)
    values[:fade] *= np.sin(np.linspace(0, math.pi / 2, fade))[:, None] ** 2
    values[-fade:] *= np.cos(np.linspace(0, math.pi / 2, fade))[:, None] ** 2
    music[first:last] += values
    music_records.append({'title': title, 'start': first / rate, 'end': last / rate,
                          'target_lufs': target, 'credit': track['license_page']})
rooms=[]
rng = np.random.default_rng(503202)
for scene in t['scenes']:
    n=scene['scene']
    edge=round(.62*rate)
    first,last=max(0,scene['first']*1600-edge),min(t['body_frames']*1600,scene['last']*1600+edge)
    size=last-first
    low,high,rms={1:(69,260,.00138),2:(61,231,.00105),3:(92,348,.00084),
        4:(90,455,.00090),5:(64,236,.00076),6:(84,328,.00104),7:(110,597,.00144),
        8:(84,472,.00102),9:(152,975,.00117),10:(83,237,.00046),11:(116,568,.00094),
        12:(90,332,.00054),13:(83,263,.00047),14:(63,304,.0009)}[n]
    knots=np.arange(0,size+rate*2,rate*2)
    envi=np.interp(np.arange(size),knots,rng.uniform(.69,1.21,len(knots))).astype(np.float32)
    envi[:edge*2]*=np.linspace(0,1,edge*2)**.5
    envi[-edge*2:]*=np.linspace(1,0,edge*2)**.5
    for channel,freq in [(2,[low,high]),(0,[2*low,high*2.8]),(1,[2*low,high*2.8])]:
        noise=signal.sosfilt(signal.butter(2,freq,btype='bandpass',fs=rate,output='sos'),
            rng.standard_normal(size,dtype=np.float32)).astype(np.float32)
        noise*=envi*(rms if channel==2 else .42*rms)/noise.std()
        if channel==2:
            effects[first:last]+=noise[:,None]
        else:
            effects[first:last,channel]+=noise
    rooms.append(dict(scene=n,start=first/rate,end=last/rate,air_band_hz=[low,high],base_rms=rms))
del noise,envi
for shot in t['shots']:
    asset = shot['asset_id']
    start, duration = shot['first'] / 30, (shot['last'] - shot['first']) / 30
    cues = []
    if asset == 'scene_01_04': cues = [('cloth', .4, 1.3, .32)]
    if asset == 'scene_01_03': cues = [('scrape', .5, min(1.6, duration - .6), .65)]
    if asset == 'scene_01_05': cues = [('cloth', .2, .7, .22)]
    if asset == 'scene_02_01': cues = [('tray_slide', .06, min(1.9, duration - .2), 1.0), ('door', min(2.15, duration - .4), .38, .6)]
    if asset == 'scene_02_02': cues = [('air', .25, 1.1, .16)]
    if asset == 'scene_02_04': cues = [('cloth', .1, .75, .25)]
    if asset == 'scene_02_05': cues = [('wet', duration * .45, .3, .24)]
    if asset == 'scene_03_01': cues = [('paper', .15, .65, .62), ('paper', duration * .65, .5, .43)]
    if asset == 'scene_03_02': cues = [('paper', .06, .3, .35)]
    if asset == 'scene_03_03': cues = [('metal', .18, .33, .42), ('metal', min(1.4, duration * .7), .2, .24)]
    if asset in ['scene_03_04', 'scene_03_05']: cues = [('cloth', .28, .8, .23)]
    if asset == 'scene_04_01': cues = [('ceramic', duration * .69, .35, .8)]
    if asset == 'scene_04_02': cues = [('tray_slide', .1, min(1.6, duration * .7), .55), ('ceramic', duration * .74, .3, .4)]
    if asset == 'scene_04_04': cues = [('wet', duration * .42, .3, .22)]
    if asset == 'scene_04_05': cues = [('ceramic', duration * .58, .38, .65)]
    if asset == 'scene_05_01': cues = [('paper', .1, .6, .45), ('wood', min(1.0, duration * .6), .18, .4)]
    if asset == 'scene_05_02': cues = [('cloth', .3, .5, .22)]
    if asset == 'scene_05_03': cues = [('snap', .015, .16, .65), ('paper', duration * .6, .35, .22)]
    if asset == 'scene_05_04': cues = [('crayon', .18, .7, .65), ('crayon', duration * .39, .8, .5), ('crayon', duration * .75, .65, .55)]
    if asset == 'scene_06_02': cues = [('metal', .15, .3, .3)]
    if asset == 'scene_06_03': cues = [('cloth', .25, .6, .18)]
    if asset == 'scene_06_04': cues = [('metal', .15, .25, .4), ('wet', duration * .55, .35, .25), ('metal', duration * .86, .25, .3)]
    if asset == 'scene_07_02': cues = [('cloth', .2, .7, .18)]
    if asset == 'scene_07_03': cues = [('knife', .15, .18, .74), ('knife', duration * .45, .17, .6), ('scrape', duration * .58, min(.7, duration * .2), .2), ('knife', duration * .91, .18, .5)]
    if asset == 'scene_07_04': cues = [('knife', duration * .33, .18, .65), ('scrape', duration * .57, .55, .24)]
    if asset == 'scene_07_05': cues = [('wood', .1, .2, .2)]
    if asset == 'scene_08_01': cues = [('water', 0, duration, .7)]
    if asset == 'scene_08_02': cues = [('water', 0, duration, .45), ('wet', duration * .41, .4, .45), ('wet', duration * .76, .3, .35)]
    if asset == 'scene_08_03': cues = [('pour', .03, min(1.65, duration - .1), .6)]
    if asset == 'scene_08_04': cues = [('ceramic', .13, .4, .56)]
    if asset == 'scene_09_01': cues = [('leaf', .05, max(.3, duration - .1), .35)]
    if asset == 'scene_09_02': cues = [('leaf', .24, .7, .35)]
    if asset == 'scene_09_03': cues = [('leaf', .45, .8, .28)]
    if asset == 'scene_09_04': cues = [('leaf', .1, .6, .22), ('glass', duration * .61, .3, .4), ('wet', duration * .76, .4, .22)]
    if asset == 'scene_09_05': cues = [('leaf', .4, .9, .2)]
    if asset == 'scene_11_01': cues = [('cloth', .08, .65, .22)]
    if asset == 'scene_11_02': cues = [('glass', duration * .58, .35, .58), ('cloth', duration * .73, .45, .22)]
    if asset == 'scene_11_03': cues = [('ceramic', duration * .27, .4, .65), ('ceramic', duration * .72, .4, .58)]
    if asset == 'scene_11_04': cues = [('footstep', .06, .25, .3), ('door', .4, .4, .3)]
    if asset == 'scene_11_05': cues = [('wood', .18, .35, .23)]
    if asset == 'scene_12_03': cues = [('ceramic', .18, .3, .23), ('metal', duration * .48, .25, .2)]
    if asset == 'scene_12_04':
        motion = shot['source_motion']
        available = min(motion['duration'], 4.7083333333)
        speed = max(1, min(1.35, duration / available))
        extinction = (4.8 - (motion['trim_end'] - available)) * speed
        cues = [('air', max(0,extinction-2.33),1.38,.23),('candle', max(0, extinction - .4), .53, .45)]
    if asset == 'scene_12_05': cues = [('ceramic', duration * .47, .33, .52), ('cloth', duration * .62, .45, .18)]
    if asset == 'scene_13_02': cues = [('wood', .1, .35, .3), ('cloth', .25, .8, .3)]
    if asset == 'scene_13_04': cues = [('cloth', .2, .65, .22)]
    if asset == 'scene_14_03': cues = [('tray_slide', .06, .65, .33)]
    if asset == 'scene_14_05': cues = [('soil', .35, .8, .4), ('leaf', duration * .69, .75, .2)]
    if asset=='scene_01_01':
        cues=[('footstep',q,.28,.36+.05*i) for i,q in enumerate([.24,1.02,1.76,2.59,3.32,4.15,4.95]) if q<duration-.3]
    if asset=='scene_01_02': cues=[('scrape',.04,.73,.21)]
    if asset=='scene_02_03' and shot['scene']==2: cues=[('footstep',q,.3,.38*(.84**i)) for i,q in enumerate([.12,.65,1.12,1.68,2.26,2.81,3.34,3.98,4.46]) if q<duration]
    if asset=='scene_04_03': cues=[('cloth',.37,.65,.2)]
    if asset=='scene_05_03': cues=[('snap',.02,.21,.93),('paper',.22,.56,.37)]
    if asset=='scene_05_05': cues=[('wood',.08,.22,.24)]
    if asset=='scene_06_01': cues=[('footstep',q,.25,.43+(i%2)*.09) for i,q in enumerate(np.arange(.24,duration-.1,.655))]
    if asset=='scene_06_05': cues=[('cloth',.1,1.0,.2)]
    if asset=='scene_07_01': cues=[('metal',.25,.7,.32),('cloth',1.5,.9,.17)]
    if asset=='scene_08_05': cues=[('footstep',.16,.39,.23),('footstep',.89,.33,.18)]
    if asset=='scene_10_05': cues=[('footstep',.12,.28,.38),('footstep',.81,.35,.29),('cloth',1.1,.71,.18)]
    if asset=='scene_11_04': cues=[('door',.21,.52,.36),('footstep',1.01,.25,.38),('footstep',1.82,.27,.26)]
    if asset=='scene_12_01': cues=[('air',.4,.72,.09)]
    if asset=='scene_13_01': cues=[('metal',.13,.2,.33),('cloth',.34,.62,.22)]
    if asset=='scene_13_03': cues=[('cloth',.65,1,.18)]
    if asset=='scene_14_02': cues=[('scrape',.28,.75,.23)]
    if asset=='scene_14_04': cues=[('air',.16,1.4,.11)]
    if asset=='scene_14_03' and shot['scene']==4: cues=[('air',duration*.56,.83,.12)]
    if asset=='scene_02_02' and shot['angle'][0]==1: cues += [('wood',duration*.66,.19,.27),('wood',duration*.66+.31,.14,.17)]
    if asset=='scene_03_03' and shot['scene']==3: cues=[('wood',.1,.17,.48),('metal',.16,.23,.18),('air',duration*.67,1.01,.17)]
    if asset=='scene_03_05' and shot['source_motion']:
        cues=[('cloth',.23,.52,.3),('cloth',duration*.41,.65,.36),('glass',duration*.63,.23,.12),('air',duration*.74,1.35,.12)]
    if asset=='scene_04_02':
        cues=[('door',.14,.5,.42),('cloth',.47,.68,.26),('ceramic',1.62,.32,.24)] if shot['angle'][0]==1 else [('cloth',.16,.68,.37)]
    if asset=='scene_04_04' and shot['scene']==4: cues+=[('air',duration*.47,1.35,.23)]
    if asset=='scene_06_03': cues+=[('air',duration*.54,1.48,.24)]
    if asset=='scene_06_04' and shot['angle'][0]==1: cues+=[('glass',.04,.51,.45)]
    if asset=='scene_07_04': cues+=[('sizzle',0,duration,.28)]
    if asset=='scene_09_01': cues+=[('bird',duration*.22,.34,.13),('bird',duration*.22+.42,.23,.10)]
    if asset=='scene_09_05' and shot['scene']==9: cues+=[('bird',duration*.56,.28,.085)]
    if asset=='scene_10_04' and shot['cue']==3: cues=[('wood',duration*.46,.4,.34),('air',duration*.72,.93,.2)]
    if asset=='scene_12_02': cues=[('air',duration*.39,min(1.41,duration*.5),.205)]
    if shot['source_motion']:
        take=shot['source_motion']
        scale=max(1,min(1.35,duration/take['duration']))/take['fps']
        if asset=='scene_07_03':
            cues=[('knife',10*scale,.18,.66),('knife',36*scale,.18,.73),('knife',64*scale,.19,.62),
                ('scrape',75*scale,.67,.19),('wet',92*scale,.48,.18),('wood',119*scale,.19,.17)]
        if asset=='scene_07_04':
            cues=[('knife',14*scale,.17,.64),('scrape',19*scale,15*scale,.21),('knife',39*scale,.19,.58),
                ('knife',75*scale,.18,.41),('sizzle',0,duration,.31)]
        if asset=='scene_05_04':
            cues=[('crayon',.04,26*scale,.54),('crayon',31*scale,20*scale,.68),
                ('crayon',57*scale,16*scale,.6),('crayon',81*scale,21*scale,.56),('crayon',112*scale,23*scale,.45)]
        if asset=='insert_03_02':
            cues=[('metal',.18,.3,.28),('metal',31*scale,.49,.48),('metal',86*scale,.31,.33)]
        if asset=='scene_09_04':
            cues=[('leaf',.19,.81,.21),('wet',24*scale,.29,.23),('glass',67*scale,.43,.35)]
    if asset.startswith('insert_'):
        name=asset[7:]
        cues={
        '01_01':[('leaf',.14,1.24,.54),('scrape',duration*.7,.6,.19)],
        '01_02':[('cloth',.26,.54,.22)],
        '01_04':[('metal',.26,.32,.38),('tray_slide',.47,.38,.38),('door',.85,.5,.88)],
        '01_05':[('scrape',.24,min(2.2,duration*.57),.6),('soil',duration*.76,.21,.25)],
        '02_01':[('footstep',q,.29,.59*(.9**i)) for i,q in enumerate([.05,.54,1.14,1.76,2.37,2.96,3.56,4.22]) if q<duration],
        '02_02':[('air',.46,1.36,.26),('air',duration*.6,1.5,.2)],
        '02_03':[('metal',.35,.22,.36),('wet',.81,.61,.23)],
        '02_05':[('door',.06,.49,.41),('metal',.25,.36,.21)],
        '02_06':[('wet',.11,.35,.34),('metal',.19,.19,.21)],
        '05_05':[('paper',.25,1.04,.29),('wood',duration*.55,.25,.28)],
        '05_06':[('air',.44,1.49,.25)],
        '05_07':[('paper',.17,.53,.28),('crayon',duration*.67,.38,.32)],
        '06_05':[('metal',duration*.55,.19,.43)],
        '06_06':[('metal',.27,.37,.27),('ceramic',duration*.67,.35,.25)],
        '08_06':[('water',0,duration,.53),('metal',duration*.32,.27,.44),('wet',duration*.73,.29,.36)],
        '09_06':[('leaf',.23,.67,.31),('cloth',duration*.71,.68,.29)],
        '11_11':[('wood',.09,.35,.34),('scrape',.28,.56,.28),('air',duration*.63,1.23,.18)],
        '02_04':[('cloth',.1,.61,.21)],
        '03_01':[('paper',.17,.54,.63),('paper',1.15,.81,.48)],
        '03_02':[('metal',.35,.53,.38),('metal',duration*.69,.27,.22)],
        '03_03':[('paper',.21,.61,.3)],
        '03_04':[('glass',.16,.4,.18),('cloth',duration*.4,.61,.23)],
        '04_01':[('ceramic',duration*.45,.51,.69),('metal',duration*.48,.26,.22)],
        '04_02':[('ceramic',.13,.27,.36)],
        '04_03':[('wet',duration*.72,.31,.32),('wet',duration*.87,.35,.26),('ceramic',duration*.93,.22,.24)],
        '04_04':[('cloth',.42,.57,.25)],
        '04_05':[('ceramic',.03,.42,.65),('ceramic',.15,.24,.27)],
        '05_01':[('paper',.17,.63,.35),('wood',duration*.44,.29,.4)],
        '05_02':[('paper',.15,.41,.31),('soil',.67,.4,.3)],
        '05_03':[('crayon',.28,.71,.36)],
        '05_04':[('cloth',.14,.62,.28)],
        '06_01':[('footstep',q,.27,.28) for q in np.arange(.34,duration,.66)]+[('metal',.6,.55,.44),('glass',duration*.64,.32,.32)],
        '06_02':[('glass',.26,.56,.32)],
        '06_03':[('metal',.21,.26,.44),('ceramic',duration*.72,.24,.48)],
        '06_04':[('cloth',.26,.8,.23)],
        '07_01':[('pour',.08,max(.35,duration-.2),.205),('glass',duration*.24,.14,.105)],
        '07_02':[('sizzle',0,duration,.92)],
        '07_03':[('sizzle',0,duration,.43),('air',duration*.34,1.2,.21)],
        '07_04':[('cloth',.21,.6,.18)],
        '07_05':[('wood',.12,.25,.43),('wet',duration*.37,.47,.37)],
        '08_01':[('water',0,duration,.56),('wet',.76,.29,.48),('wet',1.42,.27,.41),('metal',duration*.87,.22,.48)],
        '08_02':[('wet',.05,.46,.48),('ceramic',.54,.35,.45)],
        '08_03':[('pour',.15,duration*.66,.51),('metal',duration*.83,.32,.48)],
        '08_04':[('ceramic',.04,.21,.32)],
        '08_05':[('cloth',.19,.75,.22)],
        '09_01':[('leaf',.14,duration*.77,.3),('wet',duration*.61,.16,.48)],
        '09_02':[('leaf',.09,.35,.47),('leaf',1.04,.46,.3)],
        '09_03':[('cloth',.23,.82,.22),('leaf',duration*.42,.83,.4)],
        '09_04':[('glass',.13,.69,.36),('wet',.45,.32,.43),('wet',1.07,.28,.26)],
        '09_05':[('leaf',.4,.9,.4)],
        '10_01':[('wood',.16,.16,.24)],
        '10_02':[('air',.24,1.31,.16)],
        '10_03':[('cloth',.24,.74,.18)],
        '11_01':[('cloth',.08,min(2,duration*.53),.72),('cloth',duration*.72,.95,.41)],
        '11_02':[('metal',.12,.24,.71),('ceramic',.48,.32,.47)],
        '11_03':[('paper',.17,1.15,.65),('wood',1.23,.26,.35)],
        '11_04':[('leaf',.22,.38,.45),('ceramic',duration*.6,.41,.49)],
        '11_05':[('cloth',duration*.53,duration*.43,.47),('ceramic',duration*.89,.19,.16)],
        '11_06':[('footstep',.15,.22,.38),('cloth',.38,.93,.24)],
        '11_07':[('ceramic',.12,.28,.52),('ceramic',duration*.74,.38,.48)],
        '11_10':[('door',.12,.42,.34),('footstep',.53,.26,.42),('footstep',1.19,.28,.38)],
        '11_09':[('wood',.19,.3,.24)],
        '12_01':[('scrape',.06,.28,.52),('candle',.32,.47,.46)],
        '12_02':[('air',.54,1.45,.13)],
        '12_03':[('scrape',.08,.73,.6),('wood',.8,.27,.52)],
        '12_04':[('cloth',.26,.8,.33)],
        '12_06':[('ceramic',.24,.41,.48),('cloth',.47,.76,.34)],
        '12_10':[('metal',.2,.28,.41),('ceramic',.57,.33,.37)],
        '12_08':[('air',.56,1.35,.18)],
        '12_09':[('ceramic',.21,.3,.4),('metal',duration*.65,.31,.32)],
        '13_01':[('metal',.17,.49,.37)],
        '13_02':[('cloth',.12,.59,.19)],
        '13_06':[('air',.32,.91,.16)],
        '13_04':[('cloth',.53,.57,.21)],
        '14_01':[('soil',.14,1.12,.51),('soil',duration*.65,.76,.42)],
        '14_02':[('leaf',.31,.95,.24)],
        '14_03':[('leaf',.24,1.05,.41)],
        '14_04':[('soil',.21,1.23,.31)]}.get(name,[])
    if shot['angle'][0]>1 and asset not in ['scene_01_02','scene_08_01']:
        cues=[(k,o,s,v*.56) for k,o,s,v in cues if k not in ['door','snap','footstep']]
    if shot['scene']==14 and asset=='insert_02_01':
        cues=[('footstep',.12,.21,.4),('footstep',.74,.26,.32),('footstep',1.34,.23,.26),('footstep',1.97,.3,.22),('footstep',2.52,.25,.15)]
    if shot['scene']==14 and asset.startswith('scene_02_01'):
        cues=[('tray_slide',.03,1.05,.45)]
    for kind, offset, seconds, volume in cues:
        seconds = min(seconds, duration - offset)
        if seconds > .05:
            events.append({'kind': kind, 'start': start + offset, 'duration': seconds, 'relative_volume': volume,
                           'shot': shot['id'], 'asset': asset})
field={}
sources={}
clips={'knife':([5.08,5.72,6.32,6.97,7.6,9.18,13.12,13.78],.175,.135,-1.5),
    'water':([.67,8.15,12.71,3.18],0,10,-5.4),'sizzle':([.61,3.76,13.92,8.12],0,10,-4.5),
    'leaf':([.46,4.28,8.77,10.38,11.36,13.64,15.15],.02,.84,-3.8),
    'footstep':([.07],.06,.44,-1.1),'paper':([7.85,9.5,10.62,11.4,12.36,13.24],.18,.31,-.2),
    'ceramic':([4.25,4.58,5.11,11.27,11.51,7.66],.058,.225,-1.1),
    'soil':([2.29,5.03,6.17,10.52,11.76,13.25],.235,.47,-2.2),
    'cloth':([.33,1.39,2.6,3.87,5.63,6.77,8.21],.22,.38,-1.9),
    'snap':([.28],.033,.195,.6),'glass':([.02],.02,.18,-3),
    'door':([.53,.96],.16,.37,-.2),'crayon':([1.22,2.12,2.64,3.48,4.25],.04,.84,-3.2),
    'scrape':([.19,.33],.18,.78,-6),'tray_slide':([4.05,8.8,13.61],.31,.69,-10)}
for kind in clips:
    item=json.loads((OUT/'field_recordings'/(kind+'.json')).read_text(encoding='utf-8'))
    file=EPISODE/item['file']
    assert item['license']=='CC0 1.0' and hashlib.sha256(file.read_bytes()).hexdigest()==item['sha256']
    raw=subprocess.check_output([FF,'-nostdin','-v','error','-i',str(file),'-ar',str(rate),'-ac','1','-f','f32le','pipe:1'])
    field[kind]=np.frombuffer(raw,dtype='<f4')
    sources[kind]=item
occurrences={k:0 for k in clips}
for number, event in enumerate(events):
    kind, seconds = event['kind'], event['duration']
    length = round(seconds * rate)
    clock = np.arange(length) / rate
    rng = np.random.default_rng(503202 + number)
    noise = rng.standard_normal(length)
    if kind=='bird':
        sound=np.sin(2*math.pi*(rng.uniform(1870,2070)*clock+1870*clock**2+1.4*np.sin(47*clock)))
        sound*=np.sin(np.arange(length)*math.pi/length)**2
    elif kind=='footstep':
        body=signal.sosfilt(signal.butter(3,[68,410],btype='bandpass',fs=rate,output='sos'),noise)
        toe=signal.sosfilt(signal.butter(2,[470,3500],btype='bandpass',fs=rate,output='sos'),noise)
        attack=rng.uniform(70,93)
        sound=(1.8*body+.31*np.sin(2*math.pi*(attack*clock-64*clock**2)))*np.exp(-clock*28)
        sound+=toe*(.24*np.exp(-clock*69)+rng.uniform(.085,.19)*np.exp(-((clock-rng.uniform(.052,.098))/.024)**2))
    elif kind in ['ceramic', 'metal', 'glass', 'wood', 'knife', 'snap', 'door']:
        frequencies = {'ceramic': [937, 1763, 3219, 4861], 'glass': [1617, 3491, 5791],
            'metal': [241, 713, 1347, 2219], 'wood': [151, 397, 893], 'knife': [171, 463, 1171],
            'snap': [193, 711, 1651], 'door': [83, 197, 581], 'footstep': [72, 137, 233]}[kind]
        sound = np.zeros(length)
        decay = 30 if kind in ['knife', 'snap', 'wood'] else 20 if kind in ['ceramic', 'glass'] else 13
        for harmonic, frequency in enumerate(frequencies, 1):
            sound += np.sin(2 * math.pi * frequency * rng.uniform(.978,1.022) * clock + rng.uniform(-.1, .1)) * np.exp(-clock * decay * (1 + harmonic * .43)) / (harmonic ** .7)
        transient = signal.sosfilt(signal.butter(2, [120, 10500], btype='bandpass', fs=rate, output='sos'), noise)
        sound = sound * (.18 if kind in ['ceramic', 'glass', 'knife'] else .35) + transient * np.exp(-clock * (180 if kind == 'knife' else 100))
        sound *= 1 - np.exp(-clock * 3000)
        if kind in ['knife','snap','door','ceramic']:
            bounce=round(rate*rng.uniform(.018,.046))
            if bounce<length:
                sound[bounce:]+=sound[:-bounce].copy()*(.37 if kind=='door' else .19)
        if kind in ['wood','knife','door']:
            body=signal.sosfilt(signal.butter(2,[68,560],btype='bandpass',fs=rate,output='sos'),noise)
            sound+=body*np.exp(-clock*(11 if kind=='door' else 34))*2.1
    elif kind in ['water','pour','wet','sizzle']:
        boiling=kind=='water'
        frying=kind=='sizzle'
        surface=signal.sosfilt(signal.butter(3,[870,9300] if frying else [85,720],btype='bandpass',fs=rate,output='sos'),noise)
        bed=signal.sosfilt(signal.butter(2,[130,2250] if frying else [100,310],btype='bandpass',fs=rate,output='sos'),noise)
        sound=surface*(.09 if frying else .24)+bed*.35
        density={'sizzle':147,'water':122,'pour':84,'wet':19}[kind]
        for at in rng.integers(0,length,size=max(1,round(seconds*density))):
            size=min(length-at,round(rate*rng.uniform(.009,.048)))
            local=np.arange(size)/rate
            if frying:
                grain=noise[at:at+size]*np.exp(-local*rng.uniform(330,1600))
            else:
                hz=np.exp(rng.uniform(np.log(160 if boiling else 240),np.log(920 if boiling else 1610)))
                grain=np.sin(2*math.pi*hz*(local+rng.uniform(1.1,4.5)*local**2))
                grain+=.27*np.sin(2*math.pi*local*hz*2.16)+.3*noise[at:at+size]
                grain*=np.exp(-local*(.16*hz+58))*(1-np.exp(-local*3000))
            sound[at:at+size]+=grain*rng.uniform(.06,.82)**1.6
        drift=np.interp(clock,np.linspace(0,seconds,max(4,round(seconds*4))),rng.uniform(.55,1,max(4,round(seconds*4))))
        sound*=drift*np.minimum(1,clock/.12)*np.minimum(1,(seconds-clock)/.19)
    elif kind in ['paper','cloth','leaf','soil']:
        lo,hi,density,decay={'paper':(370,4700,128,290),'cloth':(112,1500,46,91),
            'leaf':(610,6300,78,430),'soil':(193,3200,186,512)}[kind]
        excitations=np.zeros(length)
        for spot in rng.uniform(.08,.92,max(2,round(seconds*5))):
            count_grains=max(7,round(density*.26))
            points=rng.normal(spot,.067,count_grains)
            for at in np.asarray(points[(points>0)&(points<.99)]*length,dtype=int):
                excitations[at]+=rng.uniform(-1,1)*rng.random()
        decay_time=np.arange(min(length,round(.15*rate)))/rate
        response=rng.standard_normal(len(decay_time))*np.exp(-decay_time*decay)
        response=signal.sosfilt(signal.butter(3,[lo*rng.uniform(.8,1.2),hi*rng.uniform(.74,1.15)],btype='bandpass',fs=rate,output='sos'),response)
        sound=signal.fftconvolve(excitations,response)[:length]
        if kind=='paper':
            sound+=signal.sosfilt(signal.butter(2,[160,740],fs=rate,btype='bandpass',output='sos'),noise)*np.exp(-((clock-seconds*.43)/.082)**2)*1.14
        if kind=='cloth':
            sound+=.29*signal.sosfilt(signal.butter(3,[98,813],fs=rate,btype='bandpass',output='sos'),noise)*np.sin(math.pi*clock/seconds)**2
    elif kind in ['air','candle']:
        breath=signal.sosfilt(signal.butter(3,[125,515] if kind=='air' else [92,860],btype='bandpass',fs=rate,output='sos'),noise)
        whisper=signal.sosfilt(signal.butter(2,[680,1570],btype='bandpass',fs=rate,output='sos'),noise)
        f=clock/seconds
        sound=(breath+.21*whisper)*np.sin(math.pi*f)**1.8*np.exp(-f*(2.6 if kind=='candle' else .95))
        sound*=np.interp(f,np.linspace(0,1,13),rng.uniform(.61,1,13))
    else:
        lo,hi,base_freq={'crayon':(650,3220,1003),'scrape':(162,1440,560),'tray_slide':(96,897,357)}[kind]
        f=clock/seconds
        speed=np.maximum(.01,np.sin(math.pi*f))**.42
        rough=np.interp(f,np.linspace(0,1,35),rng.uniform(.12,1.1,35))
        sound=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=rate,output='sos'),noise)*rough
        tone=base_freq*rng.uniform(.75,1.23)
        phase=2*math.pi*np.cumsum(tone*(.72+.45*speed+.062*rough+.018*noise))/rate
        sound+=.24*(np.sin(phase)+.31*np.sin(phase*2.16))*np.maximum(0,rough-.41)
        sound*=speed
        if kind=='tray_slide':
            for at in [.02,.34,.92]:
                start=round(at*length)
                local=clock[:length-start]
                for freq in [179,353,727,1527]:
                    sound[start:]+=.34*np.sin(2*math.pi*freq*local)*np.exp(-local*(18+freq/48))
        if kind=='scrape':
            sound+=.13*signal.sosfilt(signal.butter(2,390,fs=rate,output='sos'),noise)*speed
    relative_db={'leaf':-11,'paper':-8,'soil':-9,'cloth':-10,'air':-7,'candle':-4,
        'crayon':-5,'scrape':-7,'tray_slide':-6,'water':-5,'pour':-5,'wet':-4,'sizzle':-3,
        'footstep':-1.8,'bird':-4,'knife':2,'snap':2}.get(kind,0)
    event['material_gain_db']=relative_db
    sound *= event['relative_volume'] * .09 * 10**(relative_db/20) / max(float(np.max(np.abs(sound))), 1e-8)
    if kind=='scrape' and event['asset'] in ['scene_07_03','scene_07_04','insert_11_11','insert_12_03','insert_12_01']:
        sound*=.68
    elif kind in field:
        peaks,pre,tail,atten=clips[kind]
        serial=occurrences[kind]
        center=peaks[serial%len(peaks)]
        occurrences[kind]+=1
        p=max(0,round((center-pre)*rate))
        z=min(len(field[kind]),round((center+min(seconds,tail))*rate))
        raw=field[kind][p:z]
        wave=signal.sosfilt(signal.butter(2,65 if kind not in ['footstep','cloth'] else 40,fs=rate,output='sos',btype='highpass'),raw)
        if kind=='footstep':
            wave=signal.resample_poly(wave,100,[99,94,101,96,98,104,100][serial%7])
        if kind in ['tray_slide','scrape','cloth','leaf']:
            wave=signal.sosfilt(signal.butter(2,3250 if kind in ['tray_slide','scrape'] else 6200,btype='lowpass',fs=rate,output='sos'),wave)
        preroll=min(round(pre*rate),round(event['start']*rate))
        event['start']-=preroll/rate
        event['duration']=len(wave)/rate
        event['recording']={'source':kind,'offset':p/rate,'end':z/rate,'level_db':atten}
        wave*=event['relative_volume']*.09*10**((relative_db+atten)/20)/max(1e-6,float(np.abs(wave).max()))
        if kind in ['footstep','tray_slide','snap','knife','door','ceramic','glass']:
            layered=np.zeros(max(len(wave),preroll+len(sound)))
            layered[:len(wave)]=wave*.95
            layered[preroll:preroll+len(sound)]+=sound*(.35 if kind in ['footstep','tray_slide','door'] else .21)
            sound=layered
        else:
            sound=wave
        length=len(sound)
        edge=min(length//5,round(rate*(.104 if kind in ['sizzle','water','leaf','cloth','scrape','soil'] else .009)))
        sound[:edge]*=np.linspace(0,1,edge)
        sound[-edge:]*=np.linspace(1,0,edge)
        event['duration']=length/rate
    edge = min(round(.008 * rate), length // 5)
    sound[:edge] *= np.linspace(0, 1, edge)
    sound[-edge:] *= np.linspace(1, 0, edge)
    first = round(event['start'] * rate)
    length = min(length, count - first)
    pan = rng.uniform(-.22, .22)
    effects[first:first + length] += sound[:length, None] * np.sqrt([.5 - pan, .5 + pan])
for shot in t['shots']:
    first, duration=shot['first']/30,(shot['last']-shot['first'])/30
    key=shot['asset_id']
    offsets=[]
    if shot['scene']==10:
        if key=='scene_10_04' and shot['cue']==3: offsets=[(duration-1.77,'C4')]
        if key=='scene_10_02': offsets=[(2.79,'C4')]
        if key=='insert_10_01': offsets=[(.16,'C4')]
        if key=='insert_10_04' and shot['cue']==6: offsets=[(.33,'C4'),(.42,'D4'),(duration*.7,'D4')]
        if key=='scene_10_03' and shot['cue']==7: offsets=[(.16,'C4'),(1.04,'D4'),(duration*.59,'C4'),(duration*.85,'D4')]
        if key=='scene_10_03' and shot['cue']==8: offsets=[(.07,'C4'),(.91,'D4'),(1.84,'E4')]
        if key=='insert_10_02': offsets=[(.16,'C4'),(1.13,'D4'),(2.09,'E4')]
        if key=='scene_10_05': offsets=[(1.46,'C4'),(2.41,'D4'),(3.47,'E4')]
        if key=='insert_10_03': offsets=[(.28,'C4'),(1.25,'D4'),(2.23,'E4')]
        if key=='insert_10_04' and shot['cue']==11: offsets=[(.1,'C4'),(1.09,'D4'),(2.07,'E4')]
    if shot['scene']==3 and key=='insert_03_04': offsets=[(.12,'C4'),(1.45,'E4')]
    if shot['scene']==14 and key=='insert_10_01': offsets=[(.15,'C4'),(1.21,'D4'),(2.19,'E4')]
    if shot['scene']==14 and key=='scene_14_05': offsets=[(duration-.64,'C4'),(duration+.66,'E4'),(duration+4.35,'D4'),(duration+8.35,'C4')]
    for offset, note in offsets:
        source = EPISODE / 'music/piano_samples' / f'GPiano_sus_{note}_v2_rr1_Player.wav'
        values, sample_rate = sf.read(source, dtype='float32', always_2d=True)
        if sample_rate != rate:
            values = signal.resample_poly(values, rate, sample_rate, axis=0)
        if values.shape[1] == 1:
            values = np.repeat(values, 2, axis=1)
        values *= 10 ** ((-24 if shot['scene']==10 and key not in ['scene_10_05','insert_10_03'] else -30 if shot['scene']==10 else -33) / 20) / max(float(np.max(np.abs(values))), 1e-8)
        start = round((first + offset) * rate)
        size = min(len(values), count - start)
        effects[start:start + size] += values[:size]
        piano_records.append({'start': first + offset, 'note': note, 'source': str(source.relative_to(EPISODE))})
effects[quiet_start:quiet_end]*=.045
ir_time = np.arange(round(.38 * rate)) / rate
ir = np.random.default_rng(5031).standard_normal(len(ir_time)) * np.exp(-ir_time * 23)
ir[:round(.018 * rate)] = 0
ir /= np.linalg.norm(ir)
ir=ir.astype(np.float32)
for channel in [0, 1]:
    effects[:, channel] += signal.oaconvolve(effects[:, channel], ir)[:count] * .11
measurement = subprocess.run([FF, '-nostdin', '-hide_banner', '-f', 'f32le', '-ar', str(rate), '-ac', '2',
    '-i', 'pipe:0', '-af', 'loudnorm=I=-26:TP=-2:LRA=12:print_format=json', '-f', 'null', 'NUL'],
    input=effects.astype('<f4',copy=False).tobytes(), capture_output=True, check=True).stderr.decode('utf-8')
level = json.loads(measurement[measurement.rfind('{'):measurement.rfind('}') + 1])
fx_gain=min(5.55,10 ** ((-30.5 - float(level['input_i'])) / 20))
effects *= fx_gain
effects[:] = .42 * np.tanh(effects / .42)
duck = np.ones(count, np.float32)
for sentence in t['sentences']:
    first, last = max(0, round((sentence['start'] - .12) * rate)), min(count, round((sentence['end'] + .25) * rate))
    duck[first:last] = np.minimum(duck[first:last], .8)
duck = uniform_filter1d(duck, size=4800)
bed = music * duck[:, None] + effects * (duck[:, None]**1.87)
ending = t['body_frames'] * 1600
fade = min(count - ending, 2 * rate)
bed[-fade:] *= np.linspace(1, 0, fade)[:, None]
room = np.maximum(.00001, np.max(np.abs(bed), axis=1))
safe = np.minimum(1, np.maximum(0, .875 - np.max(np.abs(voice), axis=1)) / room)
gain = uniform_filter1d(minimum_filter1d(safe, size=4800), size=3900)
master = voice + bed * gain[:, None]
assert np.isfinite(master).all() and np.max(np.abs(master)) < .99
sf.write(OUT / 'effects.wav', effects, rate, subtype='PCM_24')
sf.write(OUT / 'music.wav', music, rate, subtype='PCM_24')
sf.write(OUT / 'narration_timeline.wav', voice, rate, subtype='PCM_24')
sf.write(WORK / 'final_mix.wav', master, rate, subtype='PCM_24')
record = {'duration': t['duration'], 'rate': rate, 'music': music_records, 'effects': events,
          'effects_target_lufs_before_ducking': -30.5, 'effects_gain':fx_gain,'extinction':ext_time,'quiet_after_extinction':[quiet_start/rate,quiet_end/rate], 'effects_before': level,
          'piano': piano_records, 'rooms':rooms, 'music_scene_10': False, 'narration_tempo': 1.0,
          'narration_gain_changed': False, 'narration_fade_or_overlap': False,
          'sample_peak_dbfs': 20 * math.log10(float(np.max(np.abs(master)))),
          'direct_audio_listening': False, 'reference': 'SCP-409 action-specific score/foley structure',
          'foley_source': 'CC0 field recordings with original granular textures, damped impacts, liquid droplets and room reflections.',
          'field_recordings':sources, 'field_event_counts':occurrences,
          'piano_source': 'Versilian VCSL CC0', 'minimum_background_headroom_gain': float(gain.min())}
(OUT / 'mix.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('장면 동작에 맞춘 효과음과 작은 음악을 합치는 단계 :: ', len(events), len(piano_records), t['duration'], record['sample_peak_dbfs'], flush=True)
