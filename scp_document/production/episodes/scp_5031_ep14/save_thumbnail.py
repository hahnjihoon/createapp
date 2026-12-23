import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('number', type=int, choices=[1, 2, 3])
parser.add_argument('source', type=Path)
parser.add_argument('--review', required=True)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
original = EPISODE / 'images' / f'thumbnail_{options.number:02}_original.png'
output = EPISODE / 'exports' / f'SCP5031_EP14_thumbnail_{options.number:02}.png'
assert not original.exists() and not output.exists()
with Image.open(options.source) as picture:
    assert picture.format == 'PNG' and 1.7 < picture.width / picture.height < 1.85
    picture.verify()
shutil.copy2(options.source, original)
subprocess.run([str(BASE / '.tools/bin/ffmpeg.exe'), '-nostdin', '-y', '-v', 'error', '-threads', '2',
                '-i', str(original), '-vf', 'scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160',
                '-frames:v', '1', '-pix_fmt', 'rgb24', '-threads', '2', str(output)], check=True)
mobile = EPISODE / 'review' / f'thumbnail_{options.number:02}_mobile.png'
subprocess.run([str(BASE / '.tools/bin/ffmpeg.exe'), '-nostdin', '-y', '-v', 'error', '-i', str(output),
                '-vf', 'scale=400:225:flags=lanczos', '-frames:v', '1', '-threads', '2', str(mobile)], check=True)
with Image.open(output) as picture:
    assert picture.format == 'PNG' and picture.size == (3840, 2160)
record = {'design': options.number, 'file': str(output.relative_to(EPISODE)), 'format': 'PNG',
          'original': str(original.relative_to(EPISODE)), 'original_individually_viewed': True,
          'review': options.review, 'mobile_review': 'pending',
          'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'conversion': 'Aspect-preserving Lanczos upscale and at most two-pixel edge crop; no creative alteration.'}
(EPISODE / 'review' / f'thumbnail_{options.number:02}.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('서로 다른 썸네일을 PNG 한 장씩 저장하는 단계 :: ', options.number, output, flush=True)
