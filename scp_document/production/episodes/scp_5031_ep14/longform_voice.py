import json, shutil, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EP = BASE/'scp_document/video/scp_5031_ep14'
CORE = BASE/'scp_document/production/scripts/narrate.py'
script = EP/'script/long03'
script.mkdir(exist_ok=True)
original = json.loads((EP/'script/scenes.json').read_text(encoding='utf-8'))
part = sys.argv[1]
text = Path(__file__).with_name('longform_'+part+'.txt').read_text(encoding='utf-8')
items, extra = [], []
for line in text.strip().splitlines():
    line = line.strip()
    if not line:
        continue
    if line.startswith('@'):
        scene = int(line[1:])
        continue
    breath, body = line.split(' ',1)
    if body.isdecimal():
        index = int(body)
        assert original[index-1]['story_scene']==scene
        content = original[index-1]['sentences'][0]
        group = 'revision_06'
        wrapping = None
    else:
        index = len(extra)+1
        group = 'long03_'+part
        content = body.replace('|',' ')
        wrapping = body.replace('|','\n')
        extra.append({'scene':index,'story_scene':scene,'sentences':[content],'pause_before':.68})
    items.append(dict(story_scene=scene,group=group,index=index,text=content,layout=wrapping,after=float(breath)))
path = script/f'{part}_voice.json'
path.write_text(json.dumps(extra,ensure_ascii=False,indent=2),encoding='utf-8')
(script/f'{part}_order.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
root=EP/'audio'/('long03_'+part)
root.mkdir(exist_ok=True)
mapping = {'SCP-5031':'에스씨피 오 공 삼 일'}
asr=script/f'{part}_digits.json'
asr.write_text(json.dumps({'-503':'오공삼','-1입니다':'일입니다','5031':'오공삼일','503':'오공삼','1입니다':'일입니다'} if part=='a' else {},ensure_ascii=False,indent=2),encoding='utf-8')
latest=max([int(x.name.split('_')[-1]) for x in root.glob('take_*')]+[1])
if len(sys.argv)>2:
    previous=root/f'take_{latest:02}'
    accepted=json.loads((previous/'accepted_units.json').read_text(encoding='utf-8'))
    latest+=1
    resume=root/f'take_{latest:02}'
    resume.mkdir()
    mapping=json.loads((previous/'spoken_map.json').read_text(encoding='utf-8'))
    for unit in accepted:
        assert extra[unit['unit']-1]['sentences']==unit['display_sentences']
        for f in previous.glob(f"unit_{unit['unit']:03}.*"):
            target=resume/f.name
            if f.suffix=='.json':
                target.write_text(f.read_text(encoding='utf-8').replace(previous.name,resume.name),encoding='utf-8')
            else:
                shutil.copy2(f,target)
for revision in range(latest,120):
    dest=root/f'take_{revision:02}'
    dest.mkdir(exist_ok=True)
    map_path=dest/'spoken_map.json'
    if map_path.is_file():
        mapping=json.loads(map_path.read_text(encoding='utf-8'))
    map_path.write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf-8')
    if not (dest/'failed.json').exists() and not (dest/'speaker_consistency.json').exists():
        with (dest/'synthesis.log').open('a',encoding='utf-8') as out:
            proc=subprocess.run([sys.executable,'-X','utf8','-u',str(CORE),'--scenes',str(path),'--asr-map',str(asr),'--spoken-map',str(map_path),'--output-dir',str(dest)],stdout=out,stderr=out)
    if (dest/'speaker_consistency.json').exists():
        assert (dest/'synthesis_complete.json').exists()
        (root/'selected.json').write_text(json.dumps({'directory':str(dest),'part':part,'count':len(extra)},ensure_ascii=False,indent=2),encoding='utf-8')
        print('보완 해설의 본문과 화자를 확인하는 단계 :: ',part,len(extra),dest,flush=True)
        break
    accepted=json.loads((dest/'accepted_units.json').read_text(encoding='utf-8')) if (dest/'accepted_units.json').exists() else []
    failed=len(accepted)+1
    review=json.loads((dest/f'unit_{failed:03}.review.json').read_text(encoding='utf-8'))
    assert not review['passed']
    display=extra[failed-1]['sentences'][0]
    variations=[display.rstrip('.?')+'. . .',display.replace(' ', ', ',1),display.replace(' ', '\n',2),display.replace(',',',\n')+'\n',display.rstrip('.?')+' ... ',display.replace(' ', '\n',1)+'\n\n',display.rstrip('.?')+' .',display.replace(' ', ', ',2)]
    i=variations.index(mapping[display])+1 if display in mapping else 0
    assert i<len(variations),(display,review['observed'])
    mapping[display]=variations[i]
    if 'SCP-5031' in display:
        mapping={display:variations[i],'SCP-5031':'에스씨피 오 공 삼 일',**{k:v for k,v in mapping.items() if k not in [display,'SCP-5031']}}
    (dest/'failed.json').write_text(json.dumps({'index':failed,'sentence':display,'retry':i+1},ensure_ascii=False,indent=2),encoding='utf-8')
    following=root/f'take_{revision+1:02}'
    if not following.exists():
        following.mkdir()
        for unit in accepted:
            for f in dest.glob(f"unit_{unit['unit']:03}.*"):
                target=following/f.name
                shutil.copy2(f,target)
                if f.suffix=='.json' and not f.name.endswith('.review.json'):
                    data=json.loads(f.read_text(encoding='utf-8'))
                    for k in ('raw_wave','target_wave','generation_raw_wave'):
                        if k in data:
                            data[k]=data[k].replace(str(dest),str(following))
                    target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('말끝을 확인하고 문장 단위로 재합성하는 단계 :: ',part,failed,i+1,flush=True)
else:
    raise RuntimeError(part)
