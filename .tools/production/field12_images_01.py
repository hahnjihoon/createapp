import argparse
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument('--id',required=True)
parser.add_argument('--source',required=True)
parser.add_argument('--references',nargs='*',default=[])
parser.add_argument('--extra',default='')
parser.add_argument('--version',default='01')
args = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_1861_ep12'
p = json.loads((root/'project_01.json').read_text(encoding='utf-8'))
key = args.id
original = root/f'references/generated_{key}_{args.version}.png'
if original.exists():
    raise RuntimeError('기존 이미지를 덮어쓰지 않습니다')
shutil.copy2(args.source,original)
im = Image.open(original).convert('RGB')
size = im.size
target = root/(f'images/shot_{int(key):02d}_{args.version}.png' if key.isdigit() else f'references/thumbnail_background_{args.version}.png')
ImageOps.fit(im,(1920,1080),Image.Resampling.LANCZOS).save(target)
prompt = p['shots'][int(key)-1]['prompt'] if key.isdigit() else (root/'prompts/thumbnail_01.txt').read_text(encoding='utf-8')
actual_prompt=root/f'prompts/actual_{key}_{args.version}.txt'
if actual_prompt.exists():
    prompt=actual_prompt.read_text(encoding='utf-8')
record = {'id':key,'source':args.source,'generator':'built-in image_gen','prompt':prompt+args.extra,'references':args.references,'workspace_original':original.relative_to(root).as_posix(),'workspace_image':target.relative_to(root).as_posix(),'native_size':size,'output_size':[1920,1080],'resampling':'종횡비 보존 확대와 0.1퍼센트 미만의 가장자리 맞춤','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'individual_review':'pending'}
(root/f'prompts/image_records/{key}_{args.version}.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if key.isdigit() and args.version!='01':
    p['shots'][int(key)-1]['image']=target.relative_to(root).as_posix()
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
records=[json.loads(x.read_text(encoding='utf-8')) for x in sorted((root/'prompts/image_records').glob('*.json'))]
(root/'prompts/generation_manifest_01.json').write_text(json.dumps({'generator':'built-in image_gen','assets':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('12화 생성 이미지와 프롬프트를 보관하는 단계 :: ',key,size,flush=True)
