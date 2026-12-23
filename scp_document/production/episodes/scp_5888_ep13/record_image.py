import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('--id', required=True)
parser.add_argument('--source', type=Path)
parser.add_argument('--review-note')
parser.add_argument('--reject', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
manifest_path = EPISODE / 'script/image_manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
shot = next(item for item in manifest if item['id'] == options.id)
destination = EPISODE / shot['file']
if options.source:
    if destination.exists() and destination.read_bytes() != options.source.read_bytes():
        archive = EPISODE / 'review/replaced_images'
        archive.mkdir(exist_ok=True)
        old_hash = hashlib.sha256(destination.read_bytes()).hexdigest()[:12]
        shutil.copy2(destination, archive / f'{destination.stem}_{old_hash}.png')
        old_review = shot.pop('original_visual_review', None)
        if old_review:
            shot.setdefault('previous_reviews', []).append({'image_sha256_prefix': old_hash, **old_review})
    if options.source.resolve() != destination.resolve():
        shutil.copy2(options.source, destination)
    shot.update(status='generated', generation_tool='built-in image_gen', generated_source=str(options.source), generated_at=datetime.now(timezone.utc).isoformat())
assert destination.is_file()
with Image.open(destination) as image:
    image.verify()
with Image.open(destination) as image:
    width, height = image.size
assert width >= 1500 and height >= 840 and abs(width / height - 16 / 9) < .025
shot.update(width=width, height=height, sha256=hashlib.sha256(destination.read_bytes()).hexdigest())
if options.review_note:
    shot['original_visual_review'] = {'status': 'rejected' if options.reject else 'passed', 'note': options.review_note,
                                      'reviewed_at': datetime.now(timezone.utc).isoformat(), 'individual_image_viewed': True}
    shot['status'] = 'rejected' if options.reject else 'reviewed'
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
print('장면 이미지와 개별 검수 상태를 보존하는 단계 :: ', shot['id'], shot['status'], width, height, flush=True)
