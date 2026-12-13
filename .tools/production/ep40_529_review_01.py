import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
cache = root / '.production'
timeline = json.loads((cache / 'timeline_01.json').read_text(encoding='utf-8'))
align = json.loads((cache / 'aligned_01.json').read_text(encoding='utf-8'))
verification = json.loads((cache / 'verification_01.json').read_text(encoding='utf-8'))
rows = []
assert all(left['end'] <= right['start'] for left, right in zip(timeline['captions'], timeline['captions'][1:]))
font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 24)
for index, cue in enumerate(timeline['captions'], 1):
    path = cache / f'review/caption_{index:03d}_01.png'
    frame = Image.open(path).convert('RGB')
    data = np.asarray(frame)[1220:1660]
    background = np.asarray(Image.open(cache / f'review/caption_{index:03d}_base_01.png').convert('RGB'))[1220:1660]
    difference = np.max(np.abs(data.astype(np.int16) - background.astype(np.int16)), axis=2)
    glyph = (np.min(data, axis=2) > 218) & (np.max(data, axis=2) - np.min(data, axis=2) < 22) & (difference > 38)
    y, x = np.nonzero(glyph)
    assert len(x) > 100, (index, cue)
    box = [int(x.min()) - 8, int(y.min()) + 1220 - 8, int(x.max()) + 9, int(y.max()) + 1220 + 9]
    assert box[0] >= 100 and box[2] <= 880 and box[1] >= 1220 and box[3] <= 1610, (index, box, cue['lines'])
    rows.append({'caption': index, 'lines': cue['lines'], 'actual_rendered_glyph_bounds_with_outline_shadow_allowance': box, 'inside_safe_area': True, 'frame': str(path.relative_to(root))})
    sheet_index = (index - 1) // 8
    offset = (index - 1) % 8
    sheet_path = cache / f'review/caption_sheet_{sheet_index + 1:02d}_01.jpg'
    if offset == 0:
        sheet = Image.new('RGB', (1800, 1840), '#172028')
    tile = frame.crop((40, 1200, 940, 1640))
    px = offset % 2 * 900
    py = offset // 2 * 460
    sheet.paste(tile, (px, py + 20))
    ImageDraw.Draw(sheet).text((px + 16, py), f'{index:02d}  {cue["start"]:.2f}–{cue["end"]:.2f}', font=font, fill='white')
    if offset == 7 or index == len(timeline['captions']):
        sheet.save(sheet_path, quality=94)
audio, sr = sf.read(root / 'audio/mix_01.wav', dtype='float32')
mono = audio.mean(axis=1)
width = round(.02 * sr)
frame_count = len(mono) // width
rms = np.sqrt(np.mean(mono[:frame_count * width].reshape(frame_count, width) ** 2, axis=1))
quiet = rms < .0025
long_gaps = []
run_start = None
body_limit = min(frame_count, math.ceil(timeline['cues'][-1]['end'] / .02))
for index in range(body_limit + 1):
    silent = bool(quiet[index]) if index < body_limit else False
    if silent and run_start is None:
        run_start = index
    if not silent and run_start is not None:
        if (index - run_start) * .02 >= 2:
            long_gaps.append({'start': run_start * .02, 'end': index * .02, 'seconds': (index - run_start) * .02})
        run_start = None
assert not long_gaps, long_gaps
for row in align['reviews']:
    assert row['text_similarity'] > .86, (row['role'], row['text_similarity'])
    assert row['recognized'].endswith(row['expected'][-5:]), (row['role'], row['expected'][-12:], row['recognized'][-12:])
verification['caption_actual_render_bounds'] = rows
verification['all_caption_rendered_frames_inside_safe_area'] = True
verification['normal_narration_gaps_at_least_two_seconds'] = long_gaps
verification['speech_text_similarity'] = {row['role']: row['text_similarity'] for row in align['reviews']}
verification['speech_review_scope'] = 'ASR comparison, waveform and timing checks; direct audio listening unavailable'
verification['asr_model'] = 'faster-whisper large-v3-turbo int8 CPU'
(cache / 'verification_01.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('EP40 실제 자막 프레임과 음성 공백을 검사하는 단계 :: ', len(rows), verification['speech_text_similarity'], flush=True)
