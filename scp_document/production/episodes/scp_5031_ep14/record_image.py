import argparse
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('shot_id')
parser.add_argument('source', type=Path)
parser.add_argument('--review', required=True)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
manifest_path = EPISODE / 'script/image_manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
shot = next(item for item in manifest if item['id'] == options.shot_id)
target = (EPISODE / shot['file']).resolve()
assert target.is_relative_to(EPISODE.resolve()) and not target.exists()
with Image.open(options.source) as picture:
    assert picture.width / picture.height > 1.7 and picture.width / picture.height < 1.85
    size = list(picture.size)
    picture.verify()
shutil.copy2(options.source, target)
shot.update(status='reviewed', sha256=hashlib.sha256(target.read_bytes()).hexdigest(), size=size,
            original_individually_viewed=True, review=options.review,
            prompt_file='script/' + shot['id'] + '.prompt.txt', generator='built-in image_gen')
request_path = EPISODE / 'script' / (shot['id'] + '.prompt.request.json')
if request_path.exists():
    shot['reference_images'] = json.loads(request_path.read_text(encoding='utf-8'))['reference_images']
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
print('개별 이미지를 확인하고 제작 폴더에 보존하는 단계 :: ', shot['id'], shot['sha256'], flush=True)
