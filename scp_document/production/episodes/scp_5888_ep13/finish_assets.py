import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
WORK = EPISODE / 'work'
EXPORTS = EPISODE / 'exports'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
while not (WORK / 'final_mux_complete.json').exists():
    print('영상 인코딩 뒤 썸네일 출력을 기다리는 단계 :: ', EXPORTS, flush=True)
    time.sleep(30)
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
archive = (WORK / 'revisions/thumbnail_formats_01').resolve()
assert archive.is_relative_to(EPISODE.resolve())
archive.mkdir(parents=True, exist_ok=True)
for relative in ['exports/SCP5888_EP13_thumbnail_01.jpg', 'exports/00_LATEST.html', 'script/thumbnail_01.json']:
    previous = (EPISODE / relative).resolve()
    target = archive / previous.name
    assert previous.is_relative_to(EPISODE.resolve()) and target.resolve().is_relative_to(archive)
    if previous.exists() and not target.exists():
        if previous.suffix == '.jpg':
            previous.replace(target)
        else:
            shutil.copy2(previous, target)
filters = 'scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160,setsar=1'
outputs = []
for number in range(1, 4):
    source = EPISODE / f'images/thumbnail_{number:02}_source.png'
    png = EXPORTS / f'SCP5888_EP13_thumbnail_{number:02}.png'
    with Image.open(source) as picture:
        picture.verify()
    if not png.exists():
        with (WORK / f'thumbnail_export_{number:02}.log').open('w', encoding='utf-8') as log:
            subprocess.run([str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
                            '-i', str(source), '-vf', filters, '-frames:v', '1', '-update', '1', '-pix_fmt', 'rgb24', str(png)], stdout=log, stderr=log, check=True)
    with Image.open(png) as picture:
        assert picture.size == (3840, 2160) and picture.format == 'PNG', (png, picture.size, picture.format)
        picture.verify()
    with Image.open(png) as picture:
        picture.resize((640, 360), Image.Resampling.LANCZOS).save(EPISODE / f'review/thumbnail_{number:02}_mobile.png')
    metadata_path = EPISODE / f'script/thumbnail_{number:02}.json'
    metadata = json.loads(metadata_path.read_text(encoding='utf-8')) if metadata_path.exists() else {}
    metadata.pop('jpg', None)
    metadata.update({'source': f'images/thumbnail_{number:02}_source.png', 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                    'prompt': (EPISODE / f'script/thumbnail_{number:02}.prompt.txt').read_text(encoding='utf-8'),
                    'reference_images': ['images/scene_01_03.png', 'images/scene_24_02.png'],
                    'generator': 'built-in image_gen', 'screenplay_thumbnail_prompt': number,
                    'original_individually_viewed': True,
                    'original_review': 'Same elderly man and photographed woman; natural hands, clear Korean title, separated historical layers, no gore or aperture.',
                    'final_size': [3840, 2160],
                    'export': 'aspect-preserving Lanczos resize and subpixel-ratio trim only; no content alteration',
                    'png': {'file': png.name, 'bytes': png.stat().st_size, 'sha256': hashlib.sha256(png.read_bytes()).hexdigest()}})
    metadata.setdefault('mobile_preview_individually_viewed', False)
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    outputs.append(metadata['png'])
assert len({item['sha256'] for item in outputs}) == 3
assert not list(EXPORTS.glob('*thumbnail*.jpg'))
html_path = EXPORTS / '00_LATEST.html'
html = html_path.read_text(encoding='utf-8').replace('poster="SCP5888_EP13_thumbnail_01.jpg"', 'poster="SCP5888_EP13_thumbnail_01.png"')
html = html.replace('<a href="SCP5888_EP13_thumbnail_01.png" download>썸네일 PNG</a><a href="SCP5888_EP13_thumbnail_01.jpg" download>썸네일 JPG</a>',
                    '<a href="SCP5888_EP13_thumbnail_01.png" download>썸네일 1 PNG</a><a href="SCP5888_EP13_thumbnail_02.png" download>썸네일 2 PNG</a><a href="SCP5888_EP13_thumbnail_03.png" download>썸네일 3 PNG</a>')
html = html.replace('<details><summary>썸네일</summary><img src="SCP5888_EP13_thumbnail_01.png" alt="세상이 잊어버린 사람 썸네일" loading="lazy"></details>',
                    '<details><summary>썸네일 PNG 3안</summary><img src="SCP5888_EP13_thumbnail_01.png" alt="썸네일 1안 얼굴 클로즈업" loading="lazy"><img src="SCP5888_EP13_thumbnail_02.png" alt="썸네일 2안 상반신" loading="lazy"><img src="SCP5888_EP13_thumbnail_03.png" alt="썸네일 3안 측면 클로즈업" loading="lazy"></details>')
html_path.write_text(html, encoding='utf-8')
print('썸네일 원본과 업로드용 이미지를 저장하는 단계 :: ', outputs, flush=True)
