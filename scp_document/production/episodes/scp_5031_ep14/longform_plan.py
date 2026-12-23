import copy, hashlib, json, math, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf

BASE = Path(__file__).resolve().parents[4]
E = BASE/'scp_document/video/scp_5031_ep14'
W = E/'work/long03'
R = E/'review/long03'
S = E/'script/long03'
for folder in (W,R,W/'segments'):
    folder.mkdir(exist_ok=True,parents=True)
profile=json.loads((BASE/'scp_document/production/voice/profile.json').read_text(encoding='utf-8'))
previous=json.loads((E/'timeline/timeline_01.json').read_text(encoding='utf-8'))
order=[]
sources={}
rate=24000
for group in ('revision_06','long03_a','long03_b'):
    root=E/'audio'/group
    if group!='revision_06':
        order+=json.loads((S/(group[-1]+'_order.json')).read_text(encoding='utf-8'))
        root=Path(json.loads((root/'selected.json').read_text(encoding='utf-8'))['directory'])
    gen=json.loads((root/'generation.json').read_text(encoding='utf-8'))
    timing=json.loads((root/'timing.json').read_text(encoding='utf-8'))
    assert gen['clone_prompt_sha256']==profile['clone_prompt_sha256'] and gen['seed']==35
    assert gen['tempo_factor']==1 and not any(gen[k] for k in ('narration_crossfade','narration_fade_out','pitch_changed'))
    pcm,sr=sf.read(root/'narration_prepared.wav',dtype='float32',always_2d=True)
    assert pcm.shape[1]==2 and sr==rate
    assert len(gen['unit_positions'])==len(timing['sentences'])
    for i,u in enumerate(gen['unit_positions'],1):
        file=root/f'unit_{i:03}'
        review=json.loads(file.with_suffix('.review.json').read_text(encoding='utf-8'))
        assert review['passed'] and review['context_detected'] and review['ending_complete_automatic']
        raw=sf.read(file.with_suffix('.context_raw.wav'),dtype='float32')[0]
        target=sf.read(file.with_suffix('.wav'),dtype='float32')[0]
        k=np.flatnonzero(target)[-1]+1
        assert len(raw)>k and np.max(np.abs(target[:k]-raw[:k]))<.00004
        assert u['all_source_samples_preserved'] and not u['fade_out'] and not u['crossfade']
    sources[group]=(root,pcm,gen,timing)
assert [i['index'] for i in order if i['group']=='revision_06']==list(range(1,59))
rests_by_action={1:.94,3:1.62,4:2.72,6:3.12,7:1.71,8:1.68,9:1.39,12:2.18,
    14:2.26,16:3.2,19:3.13,21:2.93,30:3.05,32:3.19,44:2.69,49:2.65,52:2.7,54:3.91,
    58:3.5,64:3.1,75:4.03,84:3.82,87:3.89,93:1.91,97:3.75,99:2.12,103:3.52,109:3.75,
    111:3.41,128:2.95,130:3.21,132:2.11,137:5.03,146:3.75,155:1.63,168:1.32,171:3.52}
for k,rest in rests_by_action.items():
    order[k-1]['after']=rest
for row in order:
    root,pcm,gen,timing=sources[row['group']]
    number=row['index']
    u=gen['unit_positions'][number-1]
    sentence=timing['sentences'][number-1]
    assert row['text']==sentence['text'],(row['text'],sentence['text'])
    row['src_start']=u['first_sample']
    row['src_end']=u['last_sample']
    row['samples']=u['last_sample']-u['first_sample']
    row['actual_sec']=row['samples']/rate

scenes=[]
for n in range(1,15):
    group=[r for r in order if r['story_scene']==n]
    duration=sum(r['actual_sec'] for r in group)
    rests=sum(r['after'] for r in group)
    desired=80 if n<14 else 145
    scenes.append({'scene':n,'target':desired,'natural':duration+rests,'spoken':duration,'rests':rests})
opening=1.85
body=1185
extra=body-opening-sum(r['natural'] for r in scenes)
correction=sum(r['rests'] for r in scenes)
assert -100<extra<190,extra
for rec in scenes:
    rec['adapted']=rec['natural']+extra*(.72*rec['rests']/correction+.28*rec['target']/body)
    rec['factor']=(rec['adapted']-rec['spoken'])/rec['rests']
    print('장면의 발화와 행동 시간을 배치하는 단계 :: ',rec['scene'],round(rec['spoken'],2),round(rec['adapted'],2),round(rec['factor'],2))
track=np.zeros(((body+15)*rate,2),'float32')
cursor=round(opening*rate)
sentences,units,captions=[],[],[]
for seq,row in enumerate(order,1):
    root,pcm,gen,timing=sources[row['group']]
    n,i=row['story_scene'],row['index']
    scene=scenes[n-1]
    if 'first' not in scene:
        scene['first']=round(cursor/800) if n>1 else 0
        scene['cue_frames']=[]
    scene['cue_frames'].append(round(cursor/800) if seq>1 else 0)
    end=cursor+row['samples']
    track[cursor:end]=pcm[row['src_start']:row['src_end']]
    assert np.array_equal(track[cursor:end],pcm[row['src_start']:row['src_end']])
    old=timing['sentences'][i-1]
    shift=(cursor-row['src_start'])/rate-timing['audio_timeline_offset_seconds']
    s=copy.deepcopy(old)
    for field in ('start','end'):
        s[field]+=shift
    for field in ('character_starts','character_ends'):
        s[field]=[val+shift for val in s[field]]
    s['unit'],s['scene']=seq,n
    sentences.append(s)
    if row['group']=='revision_06':
        cap=next(c for c in previous['captions'] if c['sentence_index']==i)['text']
    else:
        cap=re.sub('[^가-힣a-zA-Z0-9 \n]','',row['layout'])
    if len(cap.splitlines())==1 and len(cap.replace(' ',''))>23:
        cand=[m.start() for m in re.finditer(' ',cap)]
        j=min(cand,key=lambda v:abs(v-len(cap)/2))
        cap=cap[:j]+'\n'+cap[j+1:]
    assert len(cap.splitlines())<=2 and re.sub('[^가-힣a-zA-Z0-9]','',cap)==re.sub('[^가-힣a-zA-Z0-9]','',row['text']),(row,cap)
    pause=row['after']*scene['factor']
    capt_end=min(s['end']+.21,end/rate+pause-.08)
    captions.append({'start':max(0,s['start']-.035),'end':capt_end,'text':cap,'scene':n,'sentence_index':seq})
    units.append(dict(unit=seq,scene=n,group=row['group'],directory=str(root),source_unit=i,first_sample=cursor,
        last_sample=end,rate=rate,source_first_sample=row['src_start'],source_last_sample=row['src_end'],
        all_normalized_body_samples_preserved=True,fade_out=False,overlap=False,tempo_factor=1,rest_after=pause))
    cursor=end+round(rate*pause)
    scene['last']=round(cursor/800)
assert abs(cursor-body*rate)<800 and scenes[-1]['last']==body*30
assert all(c['end']<d['start'] for c,d in zip(captions,captions[1:]))
voicefile=E/'audio/narration_visual_03.wav'
sf.write(voicefile,track,rate,subtype='PCM_24')
assert np.array_equal(sf.read(voicefile,dtype='float32')[0],track)
check=E/'audio/long03'
check.mkdir(exist_ok=True)
sf.write(check/'narration_prepared.wav',track[:units[-1]['last_sample']],rate,subtype='PCM_24')
(check/'generation.json').write_text(json.dumps({'reference_audio':str(BASE/'scp_document/production/voice/reference.wav'),
    'tempo_factor':1,'unit_positions':units,'clone_prompt_sha256':profile['clone_prompt_sha256']},indent=2),encoding='utf-8')
ass=(E/'exports/SCP5031_EP14_subtitles_01.ass').read_text(encoding='utf-8').split('Dialogue:')[0]
srt=''
for idx,c in enumerate(captions,1):
    a,b=[],[]
    for v in (c['start'],c['end']):
        h,r=divmod(round(v*100),360000)
        m,r=divmod(r,6000)
        sec,fr=divmod(r,100)
        a.append(f'{h}:{m:02}:{sec:02}.{fr:02}')
        h,r=divmod(round(v*1000),3600000)
        m,r=divmod(r,60000)
        sec,fr=divmod(r,1000)
        b.append(f'{h:02}:{m:02}:{sec:02},{fr:03}')
    ass+=f'Dialogue: 1,{a[0]},{a[1]},Default,,0,0,0,,'+c['text'].replace('\n','\\N')+'\n'
    srt+=f"{idx}\n{b[0]} --> {b[1]}\n{c['text']}\n\n"
for suffix,data in [('ass',ass),('srt',srt)]:
    (E/f'exports/SCP5031_EP14_subtitles_03.{suffix}').write_text(data,encoding='utf-8')
(S/'narration_03.txt').write_text('\n\n'.join('\n'.join(row['text'] for row in order if row['story_scene']==n) for n in range(1,15)),encoding='utf-8')
t=dict(width=3840,height=2160,fps=30,body_frames=35550,ending_frames=450,total_frames=36000,duration=1200,
    scenes=scenes,shots=[],sentences=sentences,captions=captions,unit_positions=units,voice=str(voicefile),
    voice_tempo_factor=1,audio_delay=0,caption_font_size=188,voice_end_seconds=units[-1]['last_sample']/rate,
    narration_fade_out=False,narration_crossfade=False,source_narration_preserved=True,
    omitted_redundant_units=[],reference='SCP-409 editing and foley, full-length EP14 structure')
(W/'speech.json').write_text(json.dumps(t,ensure_ascii=False,indent=2),encoding='utf-8')
print('모든 원문 해설과 보완 해설의 배치를 마치는 단계 :: ',len(order),sum(r['actual_sec'] for r in order),max(u['rest_after'] for u in units),flush=True)
