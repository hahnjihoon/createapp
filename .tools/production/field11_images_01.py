import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageOps

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/video/scp_1983_ep11'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
records=[json.loads(path.read_text(encoding='utf-8')) for path in sorted((root/'.production/generation_records').glob('*.json'))]
previous=json.loads((root/'prompts/selected_visuals_01.json').read_text(encoding='utf-8')) if (root/'prompts/selected_visuals_01.json').exists() else {}
selected={}
for record in records:
    sid=record['id']
    if sid not in selected or record['attempt']>=selected[sid]['attempt']:
        selected[sid]=record
for sid,record in selected.items():
    source=Path(record['source'])
    original=root/f'references/generated_shot_{sid:02d}_{record["attempt"]:02d}.png'
    if not original.exists():
        shutil.copy2(source,original)
    target=root/p['shots'][sid-1]['image'] if sid<=58 else root/('references/ending_card_01.png' if sid==59 else 'references/thumbnail_background_01.png')
    photo=Image.open(original).convert('RGB')
    before=photo.size
    photo=ImageOps.fit(photo,(1920,1080),Image.Resampling.LANCZOS)
    if not target.exists() or previous.get(str(sid),{}).get('source')!=record['source']:
        photo.save(target)
    record.update(workspace_original=original.relative_to(root).as_posix(),workspace_image=target.relative_to(root).as_posix(),original_size=before,
                  output_size=[1920,1080],resampling='종횡비를 유지하는 확대와 최소 가장자리 크롭',sha256=hashlib.sha256(target.read_bytes()).hexdigest())
manifest={'selected':selected,'attempts':records,'generator':'built-in image_gen'}
(root/'prompts/generation_manifest_01.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'prompts/selected_visuals_01.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('FIELD FILES 11화 선택 이미지를 보관하는 단계 :: ',len(selected),flush=True)
