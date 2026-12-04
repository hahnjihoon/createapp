import io
import json
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/shorts/scp_7589'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
final = root / p['deliverables']['final']
assert 45000000 <= final.stat().st_size <= 50000000
assert Image.open(root / p['deliverables']['thumbnail']).size == (1080, 1920)
captions = json.loads((root / '.production/subtitle_timing_01.json').read_text(encoding='utf-8'))
original_lines = [line for scene in p['scenes'] for line in scene['lines']]
subtitle_text = ''.join(''.join(c['text']) for c in captions)
assert re.sub(r'\s', '', subtitle_text) == re.sub(r'\s', '', ''.join(original_lines))
assert all(a['end'] <= b['start'] + .000001 for a, b in zip(captions, captions[1:])), [(a['end'], b['start']) for a, b in zip(captions, captions[1:]) if a['end'] > b['start'] + .000001]
assert all(c['end'] > c['start'] and len(c['text']) <= 2 for c in captions)
assert [sum(s['scene'] == i for s in p['shots']) for i in range(1, 8)] == [3, 3, 3, 3, 3, 3, 2]
assert sum(s['frames'] for s in p['shots']) == round(p['duration_seconds'] * 30)
with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as inp:
    sr = inp.getframerate()
    voice = np.frombuffer(inp.readframes(inp.getnframes()), dtype=np.int16).astype(np.float32) / 32768
step = round(sr * .02)
blocks = voice[:len(voice) // step * step].reshape(-1, step)
active = np.flatnonzero(np.sqrt(np.mean(blocks ** 2, axis=1)) > .004)
maximum_gap = float(max(np.diff(active)) - 1) * .02
assert maximum_gap < 2
result = subprocess.run([ffmpeg, '-hide_banner', '-v', 'info', '-xerror', '-i', str(final), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', 'NUL'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
report = result.stderr.decode('utf-8', errors='replace')
(root / '.production/final_decode_01.log').write_text(report, encoding='utf-8')
assert result.returncode == 0, report[-2500:]
assert '1080x1920' in report and '30 fps' in report and 'Video: h264' in report and 'Audio: aac' in report
sheet = Image.new('RGB', (1200, 7 * 452), '#111820')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15)
for index, shot in enumerate(p['shots']):
    moment = (shot['start'] + shot['end']) / 2
    frame = subprocess.run([ffmpeg, '-v', 'error', '-ss', str(moment), '-i', str(final), '-frames:v', '1', '-vf', 'scale=240:427', '-f', 'image2pipe', '-vcodec', 'png', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
    picture = Image.open(io.BytesIO(frame)).convert('RGB')
    x, y = (index % 5) * 240, (index // 5) * 452
    sheet.paste(picture, (x, y))
    draw.text((x + 5, y + 430), f'{shot["id"]:02d}  {moment:.2f}s', font=font, fill='white')
sheet = sheet.crop((0, 0, 1200, ((len(p['shots']) + 4) // 5) * 452))
sheet.save(root / '.production/final_contact_sheet_01.jpg', quality=92)
record = {'episode': 32, 'scp_number': '7589', 'status': 'complete', 'duration_seconds': p['duration_seconds'], 'size_bytes': final.stat().st_size, 'video': {'width': 1080, 'height': 1920, 'fps': 30, 'codec': 'H.264', 'encoding': 'VBR 2-Pass'}, 'audio': {'codec': 'AAC', 'bitrate_kbps': 128, 'voice': p['voice'], 'maximum_internal_silence_seconds': maximum_gap}, 'scenes': 7, 'body_images': 20, 'narration_sentences': len(original_lines), 'subtitle_cards': len(captions), 'subtitle_text_preserved': True, 'subtitle_overlap': False, 'full_decode_passed': True, 'thumbnail': p['deliverables']['thumbnail'], 'safe_area': p['safe_area'], 'original_script': 'source_script_01.txt', 'image_prompts': 'image_prompts_01.json', 'visual_review': '.production/final_contact_sheet_01.jpg', 'attribution': p['attribution']}
(root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP32 결과물 오류 확인하는 단계 :: ', record, flush=True)
