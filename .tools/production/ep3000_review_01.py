import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_3000'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
candidate = root / p['encoding']['actual']['candidate']
if p['dialogue'] or any(c['type'] != 'narration' for c in json.loads((root / p['active_captions']).read_text(encoding='utf-8'))):
    raise RuntimeError('Direct dialogue found')
if p['duration_seconds'] > 140 or p['speech_end'] > p['duration_seconds']:
    raise RuntimeError('Duration or speech cutoff check failed')
expected = ' '.join(re.findall(r'"([^"]+)"', (root / 'source_script_01.txt').read_text(encoding='utf-8')))
actual = ' '.join(c['text'] for c in json.loads((root / p['active_captions']).read_text(encoding='utf-8')))
if re.sub(r'\s+', ' ', expected).strip() != re.sub(r'\s+', ' ', actual).strip():
    raise RuntimeError('Original narration mismatch')
if abs(p['duration_seconds'] - 132) > 1 / 30:
    raise RuntimeError('Target duration check failed')
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
result = subprocess.run([ffmpeg, '-hide_banner', '-i', str(candidate), '-f', 'null', 'NUL'], capture_output=True, text=True)
(root / '.production/decode_01.log').write_text(result.stderr, encoding='utf-8')
if result.returncode != 0:
    raise RuntimeError('영상 전체 디코딩 오류: ' + str(result.returncode))
if candidate.stat().st_size > p['encoding']['max_size_bytes']:
    raise RuntimeError('최대 파일 용량 초과')
if len(p['shots']) != 15 or len(set(shot['image'] for shot in p['shots'])) != 15:
    raise RuntimeError('최종 이미지 구성 확인 필요')
sheet = Image.new('RGB', (1080, 1632), '#10151b')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 16)
stamps = [(shot['start'] + shot['end']) / 2 for shot in p['shots']] + [p['duration_seconds'] - .7]
for index, stamp in enumerate(stamps):
    output = root / ('.production/review_frame_' + str(index + 1).zfill(2) + '_01.png')
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(candidate), '-frames:v', '1', '-update', '1', str(output)], check=True)
    frame = Image.open(output).convert('RGB').resize((216, 384), Image.Resampling.LANCZOS)
    x, y = index % 5 * 216, index // 5 * 408
    sheet.paste(frame, (x, y))
    draw.text((x + 4, y + 387), str(index + 1).zfill(2) + ' ' + str(round(stamp, 2)), font=font, fill='white')
sheet.save(root / '.production/final_review_01.jpg', quality=95)
detail_times = [2.5, p['shots'][5]['start'] + 3, p['shots'][8]['start'] + 3, p['shots'][9]['start'] + 3, p['shots'][11]['start'] + 2, p['duration_seconds'] - .7]
for pair in range(3):
    detail = Image.new('RGB', (1080, 960), '#10151b')
    for column, stamp in enumerate(detail_times[pair * 2:pair * 2 + 2]):
        output = root / ('.production/detail_frame_' + str(pair * 2 + column + 1).zfill(2) + '_01.png')
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-ss', str(stamp), '-i', str(candidate), '-frames:v', '1', '-update', '1', str(output)], check=True)
        detail.paste(Image.open(output).convert('RGB').resize((540, 960), Image.Resampling.LANCZOS), (column * 540, 0))
    detail.save(root / ('.production/detail_review_' + str(pair + 1).zfill(2) + '.jpg'), quality=96)
for line in result.stderr.splitlines():
    if 'Duration:' in line or 'Stream #0:' in line:
        print('EP19 인코딩 정보 확인하는 단계 :: ', line.strip())
print('EP19 전체 디코딩·용량 확인하는 단계 :: ', p['duration_seconds'], candidate.stat().st_size, len(p['shots']), flush=True)
