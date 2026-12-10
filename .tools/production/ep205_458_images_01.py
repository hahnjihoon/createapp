import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image,ImageOps

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_458_ep20_5'
selected=[]
for file in sorted((root/'prompts/image_records').glob('*.json')):
    rec=json.loads(file.read_text(encoding='utf-8'))
    key=rec['id']
    original=root/f'references/generated_{key}_01.png'
    if not original.exists():
        shutil.copy2(rec['source'],original)
    if rec.get('reference_only'):
        continue
    target=root/rec.get('output_image',('references/thumbnail_background_01.png' if key=='thumbnail' else f'images/shot_{key}_01.png'))
    photo=Image.open(original).convert('RGB')
    original_size=photo.size
    if rec.get('crop_box'):
        photo=photo.crop(rec['crop_box'])
    if not target.exists():
        ImageOps.fit(photo,(1080,1920),Image.Resampling.LANCZOS).save(target)
    rec.update(workspace_original=original.relative_to(root).as_posix(),workspace_image=target.relative_to(root).as_posix(),
               original_size=original_size,output_size=[1080,1920],resampling='종횡비 보존 확대와 가장자리 크롭',
               sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    selected.append(rec)
(root/'prompts/generation_manifest_01.json').write_text(json.dumps({'generator':'built-in image_gen','assets':selected},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('생성 이미지 원본과 프롬프트를 보관하는 단계 :: ',len(selected),flush=True)
