import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18901'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
candidate = root / p['encoding']['actual']['candidate']
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
blocks = re.findall(r'\n나레이션\s*\n(.*?)\n음향 연출', (root / 'source_script_01.txt').read_text(encoding='utf-8'), re.S)
expected = re.sub(r'\s+', ' ', ' '.join(blocks)).strip()
actual = re.sub(r'\s+', ' ', ' '.join(c['text'] for c in captions)).strip()
if expected != actual or len(blocks) != 6:
    raise RuntimeError('원문 나레이션 일치 확인 필요')
if p['dialogue'] or any(c['type'] != 'narration' for c in captions):
    raise RuntimeError('인물 대사 확인 필요')
if p['duration_seconds'] > 140 or p['duration_seconds'] < 130:
    raise RuntimeError('영상 재생 시간 확인 필요')
if max(c['end'] for c in captions) >= p['duration_seconds'] - 2.43:
    raise RuntimeError('마지막 나레이션 이후 암전 시간 확인 필요')
if len(p['shots']) != 20 or [len([s for s in p['shots'] if s['scene'] == i]) for i in range(1, 7)] != [3, 3, 3, 3, 4, 4]:
    raise RuntimeError('6개 장면·20컷 구성 확인 필요')
if sum(s['frames'] for s in p['shots']) != round(p['duration_seconds'] * 30):
    raise RuntimeError('영상 프레임 연속성 확인 필요')
if candidate.stat().st_size > p['encoding']['max_size_bytes']:
    raise RuntimeError('50MB 최대 용량 초과')
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
result = subprocess.run([ffmpeg, '-hide_banner', '-i', str(candidate), '-f', 'null', 'NUL'], capture_output=True, text=True)
(root / '.production/decode_01.log').write_text(result.stderr, encoding='utf-8')
if result.returncode != 0:
    raise RuntimeError('영상 전체 디코딩 오류: ' + str(result.returncode))
if '1080x1920' not in result.stderr or '30 fps' not in result.stderr or 'Video: h264' not in result.stderr or 'Audio: aac' not in result.stderr:
    raise RuntimeError('출력 코덱·해상도·프레임 확인 필요')
sheet = Image.new('RGB', (1080, 2040), '#10151b')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
stamps = [(s['start'] + s['end']) / 2 for s in p['shots']] + [p['duration_seconds'] - .7]
for index, stamp in enumerate(stamps):
    output = root / ('.production/review_frame_' + str(index + 1).zfill(2) + '_01.png')
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(candidate), '-frames:v', '1', '-update', '1', str(output)], check=True)
    frame = Image.open(output).convert('RGB').resize((216, 384), Image.Resampling.LANCZOS)
    x, y = index % 5 * 216, index // 5 * 408
    sheet.paste(frame, (x, y))
    draw.text((x + 4, y + 387), str(index + 1).zfill(2) + ' ' + str(round(stamp, 2)), font=font, fill='white')
sheet.save(root / '.production/final_review_01.jpg', quality=95)
details = [
    p['shots'][2]['start'] + 1.2, p['shots'][3]['start'] + 2.8,
    p['shots'][1]['start'] + .4, p['shots'][1]['start'] + p['shots'][1]['change_at'] + .25,
    p['shots'][8]['start'] + 3, p['shots'][11]['start'] + p['shots'][11]['change_at'] + 1.3,
    p['shots'][14]['start'] + 1, p['shots'][14]['end'] - .5,
    p['shots'][18]['start'] + 3, p['duration_seconds'] - .7,
]
for pair in range(len(details) // 2):
    detail = Image.new('RGB', (1080, 960), '#10151b')
    for column, stamp in enumerate(details[pair * 2:pair * 2 + 2]):
        output = root / ('.production/detail_frame_' + str(pair * 2 + column + 1).zfill(2) + '_01.png')
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(candidate), '-frames:v', '1', '-update', '1', str(output)], check=True)
        detail.paste(Image.open(output).convert('RGB').resize((540, 960), Image.Resampling.LANCZOS), (column * 540, 0))
    detail.save(root / ('.production/detail_review_' + str(pair + 1).zfill(2) + '.jpg'), quality=96)
for line in result.stderr.splitlines():
    if 'Duration:' in line or 'Stream #0:' in line:
        print('EP20 출력 규격 확인하는 단계 :: ', line.strip())
print('EP20 원문·20컷·전체 디코딩 확인하는 단계 :: ', len(captions), p['duration_seconds'], candidate.stat().st_size, flush=True)
