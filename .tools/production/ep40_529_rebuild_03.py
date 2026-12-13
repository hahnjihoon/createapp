import argparse
import difflib
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps

parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['setup', 'voice', 'align', 'pauses', 'art', 'prepare', 'render', 'mux', 'verify', 'publish'])
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_529_ep40'
cache = root / '.production/rebuild_03'
exports = root / 'exports'
ff = imageio_ffmpeg.get_ffmpeg_exe()
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
for folder in [root / 'audio', root / 'references', root / 'images', root / 'prompts', exports, cache / 'review']:
    folder.mkdir(parents=True, exist_ok=True)

if options.stage == 'setup':
    rows = [
        (1, 1, '몸의 절반이 사라졌는데도, 아무렇지 않게 살아가는 고양이가 있습니다.', ['몸의 절반이 사라졌는데도', '아무렇지 않게 살아가는', '고양이가 있습니다']),
        (1, 1, 'SCP-529, 반쪽고양이 조시입니다.', ['SCP529', '반쪽고양이 조시입니다']),
        (1, 2, '회색 얼룩무늬의 작은 암컷으로, 갈비뼈 뒤쪽에서 몸이 끝납니다.', ['회색 얼룩무늬의 작은 암컷으로', '갈비뼈 뒤쪽에서 몸이 끝납니다']),
        (1, 2, '뒷다리도, 꼬리도 없습니다.', ['뒷다리도 꼬리도 없습니다']),
        (1, 2, '하지만 조시는, 뒷몸이 그대로 있는 것처럼 걸어 다닙니다.', ['하지만 조시는', '뒷몸이 그대로 있는 것처럼', '걸어 다닙니다']),
        (2, 3, '몸이 끝나는 곳을 들여다봐도, 피나 내부 장기는 보이지 않습니다.', ['몸이 끝나는 곳을 들여다봐도', '피나 내부 장기는 보이지 않습니다']),
        (2, 3, '그 자리는 새까만 면으로 막혀 있으며, 만지면 살짝 눌립니다.', ['그 자리는 새까만 면으로', '막혀 있으며', '만지면 살짝 눌립니다']),
        (2, 3, '검사 결과, 나머지 몸이 투명하게 숨어 있는 것도 아니었습니다.', ['검사 결과 나머지 몸이', '투명하게 숨어 있는 것도', '아니었습니다']),
        (2, 4, '그런데도 건강에는 문제가 없었습니다.', ['그런데도 건강에는', '문제가 없었습니다']),
        (2, 4, '조시는 평범하게 먹이를 먹고, 사람의 손길에도 반응합니다.', ['조시는 평범하게 먹이를 먹고', '사람의 손길에도 반응합니다']),
        (2, 4, '다만 싫을 때는, 다른 고양이처럼 발톱을 세웁니다.', ['다만 싫을 때는', '다른 고양이처럼 발톱을 세웁니다']),
        (3, 5, '재단은 조시에게 특별한 격리 조치가 필요하지 않다고 판단했습니다.', ['재단은 조시에게', '특별한 격리 조치가', '필요하지 않다고 판단했습니다']),
        (3, 5, '현재는 시설 아래층을 자유롭게 돌아다니도록 허용하고 있습니다.', ['현재는 시설 아래층을', '자유롭게 돌아다니도록', '허용하고 있습니다']),
        (3, 6, '다만, 직원들이 지켜야 할 규칙이 하나 있습니다.', ['다만 직원들이 지켜야 할', '규칙이 하나 있습니다']),
        (3, 6, '조시에게 치즈를 먹이지 않는 것입니다.', ['조시에게 치즈를', '먹이지 않는 것입니다']),
        (3, 6, '치즈를 좋아하지만, 충분히 받지 못하면 괴로워하기 때문입니다.', ['치즈를 좋아하지만', '충분히 받지 못하면', '괴로워하기 때문입니다']),
        (3, 6, '설명되지 않은 몸을 가졌지만, 조시는 오늘도 평범한 고양이의 일상을 보내고 있습니다.', ['설명되지 않은 몸을 가졌지만', '조시는 오늘도', '평범한 고양이의 일상을', '보내고 있습니다']),
    ]
    utterances = []
    for index, (scene, shot, text, chunks) in enumerate(rows, 1):
        utterances.append({'id': index, 'scene': scene, 'shot': shot, 'text': text, 'spoken': text.replace('SCP-529', '에스씨피 오이구'), 'caption_chunks': chunks})
    shots = [{'id': index, 'scene': (index + 1) // 2, 'image': f'images/shot_{index:02d}_03.png', 'title': title} for index, title in enumerate(['정면의 조시', '반쪽 몸의 옆모습', '검은 단면', '먹이와 연구원의 손길', '시설 아래층의 일상', '치즈 급여 금지'], 1)]
    project = {'episode': 40, 'scp_number': '529', 'title': 'EP40 SCP 기밀 다큐멘터리 | SCP-529 반쪽고양이 조시', 'subtitle': '몸은 반쪽인데, 일상은 계속된다', 'width': 1080, 'height': 1920, 'fps': 30, 'requested_duration_seconds': 90, 'duration_policy': '약 1분 30초 전후로 자연스러운 연속 발화와 사건 흐름 우선', 'ending_seconds': 4, 'utterances': utterances, 'shots': shots, 'caption_font_size': 84, 'safe_area': [100, 300, 880, 1220], 'reference_audio': 'references/voice_narrator_03.wav', 'reference_text': 'references/voice_narrator_03.txt', 'audio': 'audio/EP40_narrator_continuous_03.mp3', 'source_script': 'source_script_03.md', 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'exports': {'video': 'EP40_SCP529_03.mp4', 'thumbnail': 'EP40_SCP529_thumbnail_03.png', 'subtitles_ass': 'subtitles_03.ass', 'subtitles_srt': 'subtitles_03.srt'}}
    (root / 'project_03.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    spoken = '\n\n'.join(row['spoken'] for row in utterances)
    (root / 'narration_script_03.txt').write_text(spoken + '\n', encoding='utf-8')
    project['reference_audio'] = 'references/voice_narrator_new_04.wav'
    project['reference_text'] = 'references/voice_narrator_new_04.txt'
    project['voice_policy'] = '2026-12-13 기존에 만든 모든 음색 사용 금지 지시에 따라 새로 설계한 음색만 사용'
    project['voice_design'] = 'A native Korean mature adult man with a naturally warm, settled low-mid register. An ordinary real person speaking comfortably to one adult listener, with clear Korean pronunciation, gently connected phrases and unobtrusive breaths. Quiet and matter-of-fact, friendly but restrained. A relaxed conversational rhythm, neither rushed nor dragged, with small natural variations in stress and pitch. Respect the written comma pauses and fully finish polite Korean sentence endings. Keep an unforced healthy speaking voice. No artificial age, rasp, gravel, growl, breathy whisper, booming bass, announcer cadence, trailer performance, theatrical narration or exaggerated suspense.'
    (root / 'project_03.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (root / 'audio/voice_sample_new_04.txt').write_text('\n\n'.join(row['spoken'] for row in utterances[:3]) + '\n', encoding='utf-8')
    upload = project['title'] + '\n\n몸의 절반이 사라졌는데도, 평범하게 살아가는 고양이가 있습니다.\n시설을 자유롭게 돌아다니는 조시의 특징과, 직원들이 치즈를 주면 안 되는 이유를 살펴봅니다.\n\n#SCP #SCP529 #반쪽고양이조시 #SCP재단 #미스터리 #Shorts\n'
    (exports / 'upload_text_01.txt').write_text(upload, encoding='utf-8')
    (root / 'source_attribution_03.txt').write_text('원작: SCP-529\n저자: Unknown Author\nhttps://scp-wiki.wikidot.com/scp-529\n한국어 참고: https://scpko.wikidot.com/scp-529 (Dr Devan 번역)\n원작 및 각색 영상: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n장면은 내장 image_gen으로 새로 제작한 실사 이미지 기반 재연입니다.\n', encoding='utf-8')
    print('EP40 새 연속 발화 원고를 준비하는 단계 :: ', len(spoken), len(utterances), flush=True)

if options.stage != 'setup':
    project = json.loads((root / 'project_03.json').read_text(encoding='utf-8'))

if options.stage == 'voice':
    source = base / '.tools/qwen3_runs/EP40_voice_new_04'
    shutil.copy2(source / 'narration.wav', root / project['reference_audio'])
    shutil.copy2(source / 'narration.txt', root / project['reference_text'])
    shutil.copy2(source / 'generation.json', root / 'references/voice_narrator_origin_04.json')
    print('EP40 새 음색 기준을 보관하는 단계 :: ', project['reference_audio'], flush=True)

if options.stage == 'align':
    from faster_whisper import WhisperModel
    source = base / '.tools/qwen3_runs/EP40_narrator_continuous_03/narration.wav'
    audio_data, audio_rate = sf.read(source, dtype='float32')
    model = WhisperModel(str(base / '.tools/whisper_models/turbo'), device='cpu', compute_type='int8', cpu_threads=3)
    segments, info = model.transcribe(str(source), language='ko', word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
    recognized = []
    observed = ''
    starts = []
    ends = []
    for segment in segments:
        entry = {'start': segment.start, 'end': segment.end, 'text': segment.text, 'words': []}
        for word in segment.words:
            entry['words'].append({'start': word.start, 'end': word.end, 'text': word.word})
            value = word.word.replace('SCP-529', '에스씨피오이구').replace('SCP529', '에스씨피오이구').replace('SCP', '에스씨피').replace('529', '오이구')
            value = re.sub('[^가-힣A-Za-z0-9]', '', value).lower()
            if word.start >= len(audio_data) / audio_rate or word.end <= word.start:
                continue
            for offset, char in enumerate(value):
                observed += char
                starts.append(word.start + (word.end - word.start) * offset / len(value))
                ends.append(min(len(audio_data) / audio_rate, word.start + (word.end - word.start) * (offset + 1) / len(value)))
        recognized.append(entry)
    parts = [re.sub('[^가-힣A-Za-z0-9]', '', row['spoken']).lower() for row in project['utterances']]
    expected = ''.join(parts)
    matcher = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
    indexes, source_indexes = [], []
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            indexes.append(block.a + offset)
            source_indexes.append(block.b + offset)
    assert matcher.ratio() > .85, (matcher.ratio(), observed)
    mapped_starts = np.interp(np.arange(len(expected)), indexes, np.asarray(starts)[source_indexes])
    mapped_ends = np.interp(np.arange(len(expected)), indexes, np.asarray(ends)[source_indexes])
    aligned = []
    cursor = 0
    comma_reviews = []
    for row, part in zip(project['utterances'], parts):
        item = dict(row, speech_start=float(mapped_starts[cursor]), speech_end=float(mapped_ends[cursor + len(part) - 1]), caption_spans=[])
        chunk_cursor = cursor
        for chunk in row['caption_chunks']:
            value = re.sub('[^가-힣A-Za-z0-9]', '', chunk.replace('SCP529', '에스씨피오이구')).lower()
            assert expected[chunk_cursor:chunk_cursor + len(value)] == value, (row['id'], chunk)
            item['caption_spans'].append({'text': chunk, 'start': float(mapped_starts[chunk_cursor]), 'end': float(mapped_ends[chunk_cursor + len(value) - 1])})
            chunk_cursor += len(value)
        assert chunk_cursor == cursor + len(part), row['id']
        for match in re.finditer(',', row['spoken']):
            offset = len(re.sub('[^가-힣A-Za-z0-9]', '', row['spoken'][:match.start()]))
            if 0 < offset < len(part):
                lo = max(0, float(mapped_ends[cursor + offset - 1]) - .09)
                hi = min(len(audio_data) / audio_rate, float(mapped_starts[cursor + offset]) + .09)
                samples = audio_data[round(lo * audio_rate):round(hi * audio_rate)]
                width = max(1, round(.01 * audio_rate))
                count = len(samples) // width
                levels = np.sqrt(np.mean(samples[:count * width].reshape(count, width) ** 2, axis=1)) if count else np.array([])
                best = current = 0
                for quiet in levels < .004:
                    current = current + 1 if quiet else 0
                    best = max(best, current)
                comma_reviews.append({'utterance': row['id'], 'comma_after': row['spoken'][:match.start()], 'search_start': lo, 'search_end': hi, 'longest_quiet_seconds': best * .01, 'method': 'ASR character alignment and 10 ms RMS; not direct listening'})
        aligned.append(item)
        cursor += len(part)
    differences = [{'tag': tag, 'expected': expected[a:b], 'recognized': observed[c:d]} for tag, a, b, c, d in matcher.get_opcodes() if tag != 'equal']
    result = {'audio_seconds': len(audio_data) / audio_rate, 'sample_rate': audio_rate, 'utterances': aligned, 'segments': recognized, 'text_similarity': matcher.ratio(), 'expected': expected, 'recognized': observed, 'differences': differences, 'comma_reviews': comma_reviews, 'direct_audio_listening': False, 'review_scope': 'ASR, waveform, pronunciation text comparison and time alignment; direct audio perception unavailable', 'post_synthesis_speed_change': False}
    (cache / 'alignment_03.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 새 연속 음성의 발화 시각을 확인하는 단계 :: ', result['audio_seconds'], result['text_similarity'], differences, comma_reviews, flush=True)

if options.stage == 'pauses':
    alignment = json.loads((cache / 'alignment_03.json').read_text(encoding='utf-8'))
    audio_data, audio_rate = sf.read(base / '.tools/qwen3_runs/EP40_narrator_continuous_03/narration.wav', dtype='float32')
    for review in alignment['comma_reviews']:
        center = (review['search_start'] + review['search_end']) / 2
        lo, hi = max(0, center - .5), min(len(audio_data) / audio_rate, center + .5)
        samples = audio_data[round(lo * audio_rate):round(hi * audio_rate)]
        width = round(.01 * audio_rate)
        count = len(samples) // width
        levels = np.sqrt(np.mean(samples[:count * width].reshape(count, width) ** 2, axis=1))
        runs = []
        start = None
        for index in range(count + 1):
            quiet = bool(levels[index] < .007) if index < count else False
            if quiet and start is None:
                start = index
            elif not quiet and start is not None:
                if (index - start) * .01 >= .07:
                    runs.append({'start': lo + start * .01, 'end': lo + index * .01, 'seconds': (index - start) * .01})
                start = None
        review['wider_waveform_search'] = {'start': lo, 'end': hi, 'quiet_runs': runs, 'reason': 'Whisper character timing can place comma within a merged word interval; waveform search allows a 0.5 second neighborhood', 'direct_listening': False}
    (cache / 'alignment_03.json').write_text(json.dumps(alignment, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 쉼표 주변 파형을 추가 확인하는 단계 :: ', len(alignment['comma_reviews']), flush=True)

if options.stage == 'art':
    cameras = {1: [1.0, 1.003], 2: [1.01, 1.018], 3: [1.015, 1.023], 4: [1.055, 1.065], 5: [1.018, 1.026], 6: [1.10, 1.11]}
    review = []
    for shot in project['shots']:
        original = Image.open(root / shot['image']).convert('RGB')
        fitted = ImageOps.fit(original, (1080, 1920), method=Image.Resampling.LANCZOS)
        fitted.save(cache / f"shot_{shot['id']:02d}_base_03.png")
        review.append({'shot': shot['id'], 'source': shot['image'], 'original_size': list(original.size), 'output_size': [1080, 1920], 'aspect_ratio_preserved': True, 'camera_zoom': cameras[shot['id']], 'camera_anchor': 'bottom center', 'review_status': 'pending individual original and rendered start-middle-end inspection', 'intentional_anomaly': 'missing hindquarters behind ribcage; exactly two front legs'})
    thumbnail_source = 'images/thumbnail_dynamic_source_04.png' if project.get('thumbnail_style') == 'dynamic_04' else 'images/thumbnail_background_03.png'
    thumb = ImageOps.fit(Image.open(root / thumbnail_source).convert('RGB'), (1080, 1920), method=Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(thumb)
    entries = [('SCP 기밀 다큐멘터리', 320, 48, '#d0dbe0'), ('EP.40', 397, 56, '#e2bd7b'), ('SCP-529', 482, 84, '#ffffff'), ('반쪽고양이 조시', 594, 68, '#ffffff')]
    if project.get('thumbnail_style') == 'dynamic_04':
        entries = []
    bounds = []
    for text, y, size, color in entries:
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((490, y), text, font=font, anchor='mt', stroke_width=4)
        assert box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] + 3 <= 1220, (text, box)
        draw.text((492, y + 3), text, font=font, fill='#050b10', anchor='mt', stroke_width=4, stroke_fill='#050b10')
        draw.text((490, y), text, font=font, fill=color, anchor='mt', stroke_width=4, stroke_fill='#081117')
        bounds.append({'text': text, 'bounds': list(box)})
    thumb.save(exports / project['exports']['thumbnail'])
    ending = Image.new('RGB', (1080, 1920), '#000000')
    logo = Image.open(root / 'references/scp_logo_original_01.png').convert('RGBA')
    logo = ImageOps.contain(logo, (160, 160), method=Image.Resampling.LANCZOS)
    logo_alpha = logo.getchannel('A')
    white_logo = Image.new('RGBA', logo.size, '#ffffff')
    white_logo.putalpha(logo_alpha)
    ending.paste(white_logo, (490 - logo.width // 2, 330), white_logo)
    draw = ImageDraw.Draw(ending)
    ending_entries = [('SCP-529', 540, 72), ('JOSIE THE HALF-CAT', 650, 40), ('OBJECT CLASS: SAFE', 775, 42), ('SECURE. CONTAIN. PROTECT.', 985, 32), ('확보. 격리. 보호.', 1070, 46)]
    ending_bounds = []
    for text, y, size in ending_entries:
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((490, y), text, font=font, anchor='mt')
        assert box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] <= 1220, (text, box)
        draw.text((490, y), text, font=font, fill='white', anchor='mt')
        ending_bounds.append({'text': text, 'bounds': list(box)})
    ending.save(root / 'images/ending_03.png')
    (cache / 'art_03.json').write_text(json.dumps({'shots': review, 'thumbnail_bounds': bounds, 'ending_bounds': ending_bounds, 'safe_area': [100, 300, 880, 1220], 'generator': 'built-in image_gen', 'prompt_file': 'prompts/image_prompts_03.json'}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 새 장면과 고정 엔딩을 구성하는 단계 :: ', len(review), bounds, flush=True)

if options.stage == 'prepare':
    alignment = json.loads((cache / 'alignment_03.json').read_text(encoding='utf-8'))
    merge_groups = {7: [(0, 1), (2,)], 8: [(0,), (1, 2)], 9: [(0, 1)], 12: [(0, 1), (2,)]}
    for row in alignment['utterances']:
        if row['id'] in merge_groups:
            spans = row['caption_spans']
            row['caption_spans'] = [{'text': ' '.join(spans[index]['text'] for index in group), 'start': spans[group[0]]['start'], 'end': spans[group[-1]]['end']} for group in merge_groups[row['id']]]
    preferred_lines = {
        '아무렇지 않게 살아가는': ['아무렇지 않게', '살아가는'],
        '그 자리는 새까만 면으로 막혀 있으며': ['그 자리는 새까만', '면으로 막혀 있으며'],
        '투명하게 숨어 있는 것도 아니었습니다': ['투명하게 숨어 있는', '것도 아니었습니다'],
        '그런데도 건강에는 문제가 없었습니다': ['그런데도 건강에는', '문제가 없었습니다'],
        '재단은 조시에게 특별한 격리 조치가': ['재단은 조시에게', '특별한 격리 조치가'],
        '현재는 시설 아래층을': ['현재는', '시설 아래층을'],
        '평범한 고양이의 일상을': ['평범한 고양이의', '일상을'],
    }
    font = ImageFont.truetype(font_path, 84)
    drawing = ImageDraw.Draw(Image.new('L', (1080, 1920)))
    captions = []
    audio_offset = .18
    for row in alignment['utterances']:
        for span in row['caption_spans']:
            pending = [(span['text'].split(), span['start'], span['end'])]
            while pending:
                words, start, end = pending.pop(0)
                full = ' '.join(words)
                if full in preferred_lines and max(font.getlength(line) for line in preferred_lines[full]) <= 748:
                    lines = preferred_lines[full]
                elif font.getlength(full) <= 748:
                    lines = [full]
                else:
                    candidates = []
                    for split in range(1, len(words)):
                        left, right = ' '.join(words[:split]), ' '.join(words[split:])
                        if max(font.getlength(left), font.getlength(right)) <= 748:
                            candidates.append((abs(font.getlength(left) - font.getlength(right)), [left, right]))
                    if candidates:
                        lines = min(candidates, key=lambda item: item[0])[1]
                    else:
                        assert len(words) > 1, full
                        split = len(words) // 2
                        weight = len(''.join(words[:split])) / len(''.join(words))
                        middle = start + (end - start) * weight
                        pending = [(words[:split], start, middle), (words[split:], middle, end)] + pending
                        continue
                boxes = []
                for index, line in enumerate(lines):
                    y = 1202 - (len(lines) - 1 - index) * 103
                    box = drawing.textbbox((490, y), line, font=font, anchor='mb', stroke_width=6)
                    assert box[0] >= 100 and box[2] + 2 <= 880 and box[1] >= 300 and box[3] + 2 <= 1220, (line, box)
                    boxes.append(list(box))
                captions.append({'utterance': row['id'], 'shot': row['shot'], 'start': max(0, start - .025) + audio_offset, 'end': end + .09 + audio_offset, 'lines': lines, 'bounds': boxes, 'font_size': 84})
    for left, right in zip(captions, captions[1:]):
        left['end'] = min(left['end'], right['start'] - .015)
        assert left['end'] > left['start'], left
    source = base / '.tools/qwen3_runs/EP40_narrator_continuous_03/narration.wav'
    measurement = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', str(source), '-af', 'loudnorm=I=-18:TP=-2:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, check=True)
    loudness = json.JSONDecoder().raw_decode('{' + measurement.stderr.decode('utf-8', errors='replace').rsplit('{', 1)[1])[0]
    gain_db = min(-18 - float(loudness['input_i']), -2 - float(loudness['input_tp']))
    normalized = root / 'audio/narrator_normalized_03.wav'
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(source), '-af', f'volume={gain_db:.6f}dB', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_f32le', str(normalized)], check=True)
    speech, rate = sf.read(normalized, dtype='float32')
    body_frames = math.ceil((audio_offset + len(speech) / rate + .35) * 30)
    ending_frames = round(project['ending_seconds'] * 30)
    total_frames = body_frames + ending_frames
    duration = total_frames / 30
    shots = []
    for index, shot in enumerate(project['shots']):
        start = 0 if index == 0 else next(row['speech_start'] for row in alignment['utterances'] if row['shot'] == shot['id']) + audio_offset
        end = next((row['speech_start'] + audio_offset for row in alignment['utterances'] if row['shot'] == shot['id'] + 1), body_frames / 30)
        start_frame, end_frame = round(start * 30), round(end * 30)
        shots.append(dict(shot, start_frame=start_frame, frames=end_frame - start_frame, start=start_frame / 30, end=end_frame / 30))
    count = total_frames * 1600
    mix = np.zeros(count, dtype=np.float32)
    begin = round(audio_offset * rate)
    mix[begin:begin + len(speech)] = speech
    time = np.arange(count, dtype=np.float32) / rate
    envelope = np.minimum(time / 1.0, 1) * np.minimum(np.maximum(duration - time, 0) / 1.2, 1)
    ambience = np.sin(2 * np.pi * 55 * time) * .00065 + np.sin(2 * np.pi * 110.03 * time) * .0002
    noise = np.random.default_rng(40529).normal(0, .00028, count).astype(np.float32)
    spectrum = np.fft.rfft(noise)
    frequency = np.fft.rfftfreq(count, 1 / rate)
    spectrum *= np.exp(-((frequency - 700) / 650) ** 2)
    ambience += np.fft.irfft(spectrum, n=count).astype(np.float32)
    mix += ambience * envelope
    assert np.max(np.abs(mix)) < .95
    sf.write(root / 'audio/mix_03.wav', np.column_stack([mix, mix]), rate, subtype='PCM_24')
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', str(root / 'audio/mix_03.wav'), '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '192k', str(exports / 'audio_mix_03.mp3')], check=True)
    ass = '[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Caption,Malgun Gothic,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,100,200,718,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    srt = []
    for index, cue in enumerate(captions, 1):
        ass_times, srt_times = [], []
        for second in [cue['start'], cue['end']]:
            cs, ms = round(second * 100), round(second * 1000)
            ass_times.append(f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}')
            srt_times.append(f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}')
        assert all(re.fullmatch('[가-힣A-Za-z0-9 ]+', line) for line in cue['lines'])
        value = r'\N'.join(cue['lines'])
        ass += f'Dialogue: 0,{ass_times[0]},{ass_times[1]},Caption,,0,0,0,,{{\\an2\\pos(490,1202)}}{value}\n'
        srt.append(f'{index}\n{srt_times[0]} --> {srt_times[1]}\n' + '\n'.join(cue['lines']) + '\n')
    (exports / project['exports']['subtitles_ass']).write_text(ass, encoding='utf-8')
    (exports / project['exports']['subtitles_srt']).write_text('\n'.join(srt), encoding='utf-8')
    timeline = {'fps': 30, 'duration': duration, 'body_frames': body_frames, 'total_frames': total_frames, 'audio_offset': audio_offset, 'shots': shots, 'captions': captions, 'input_loudness': loudness, 'gain_db': gain_db, 'audio_source': str(source), 'audio_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'continuous_audio_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False}
    (cache / 'timeline_03.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    project['actual_duration_seconds'] = duration
    (root / 'project_03.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 연속 음성과 두 줄 자막을 배치하는 단계 :: ', duration, len(captions), flush=True)

if options.stage in ['render', 'mux']:
    timeline = json.loads((cache / 'timeline_03.json').read_text(encoding='utf-8'))
    art = json.loads((cache / 'art_03.json').read_text(encoding='utf-8'))
    source_rows = timeline['shots'] + [{'id': 7, 'frames': 120, 'start': timeline['body_frames'] / 30, 'end': timeline['duration']}]
    filters = []
    command = [ff, '-nostdin', '-y', '-hide_banner']
    for index, shot in enumerate(source_rows):
        source = root / 'images/ending_03.png' if shot['id'] == 7 else cache / f"shot_{shot['id']:02d}_base_03.png"
        command += ['-i', str(source)]
        if shot['id'] == 7:
            filters.append(f'[{index}:v]loop=loop=119:size=1:start=0,fps=30,trim=end_frame=120,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.25,fade=t=out:st=3.5:d=0.5[v{index}]')
        else:
            start_zoom, end_zoom = art['shots'][index]['camera_zoom']
            frames = shot['frames']
            expression = f"[{index}:v]scale=2160:3840,zoompan=z='{start_zoom}+{end_zoom - start_zoom:.8f}*on/{max(1, frames - 1)}':x='(iw-iw/zoom)/2':y='ih-ih/zoom':d={frames}:s=1080x1920:fps=30,setsar=1,trim=end_frame={frames},setpts=PTS-STARTPTS"
            if shot['id'] == 6:
                expression += f",fade=t=out:st={frames / 30 - .3:.6f}:d=0.3"
            filters.append(expression + f'[v{index}]')
    filters.append(''.join(f'[v{index}]' for index in range(7)) + 'concat=n=7:v=1:a=0[out]')
    background = cache / 'background_03.mp4'
    command += ['-filter_complex', ';'.join(filters), '-filter_complex_threads', '1', '-map', '[out]', '-an', '-frames:v', str(timeline['total_frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-threads', '2', '-pix_fmt', 'yuv420p', str(background)]
    if options.stage == 'render':
        with (cache / 'background_encode_03.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=log, check=True)
        print('EP40 안정적인 6컷 카메라 이동을 저장하는 단계 :: ', timeline['duration'], flush=True)
    bitrate = round((47_500_000 * 8 / timeline['duration'] - 192_000) * .99 / 1000)
    target = exports / project['exports']['video']
    for attempt in range(2):
        for pass_number in [1, 2]:
            command = [ff, '-nostdin', '-y', '-hide_banner', '-i', str(background)]
            if pass_number == 2:
                command += ['-i', str(root / 'audio/mix_03.wav')]
            command += ['-map', '0:v:0', '-vf', 'ass=exports/' + project['exports']['subtitles_ass'], '-frames:v', str(timeline['total_frames']), '-r', '30', '-c:v', 'libx264', '-preset', 'fast', '-b:v', f'{bitrate}k', '-pass', str(pass_number), '-passlogfile', str(cache / 'x264_pass_03'), '-threads', '3', '-filter_threads', '1', '-pix_fmt', 'yuv420p']
            if pass_number == 1:
                command += ['-an', '-f', 'null', 'NUL']
            else:
                command += ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-metadata', 'title=' + project['title'], '-metadata', 'copyright=SCP-529 by Unknown Author; adaptation CC BY-SA 3.0', str(target)]
            with (cache / f'encode_pass_{pass_number}_03.log').open('w', encoding='utf-8') as log:
                subprocess.run(command, cwd=root, stdout=log, stderr=log, check=True)
            print('EP40 자막과 최종 화질을 인코딩하는 단계 :: ', pass_number, bitrate, flush=True)
        size = target.stat().st_size
        if 45_000_000 <= size <= 50_000_000:
            break
        bitrate = round(bitrate * 47_000_000 / size)
    assert 45_000_000 <= target.stat().st_size <= 50_000_000, target.stat().st_size
    print('EP40 최종 MP4를 저장하는 단계 :: ', target.stat().st_size, flush=True)

if options.stage == 'verify':
    import av
    timeline = json.loads((cache / 'timeline_03.json').read_text(encoding='utf-8'))
    alignment = json.loads((cache / 'alignment_03.json').read_text(encoding='utf-8'))
    video = exports / project['exports']['video']
    assert 45_000_000 <= video.stat().st_size <= 50_000_000
    check = subprocess.run([ff, '-nostdin', '-v', 'error', '-i', str(video), '-f', 'null', '-'], capture_output=True)
    assert check.returncode == 0 and not check.stderr, check.stderr
    container = av.open(str(video))
    stream = container.streams.video[0]
    assert stream.width == 1080 and stream.height == 1920 and stream.average_rate == 30
    assert stream.codec_context.name == 'h264'
    audio_stream = container.streams.audio[0]
    assert audio_stream.codec_context.name == 'aac' and audio_stream.codec_context.sample_rate == 48000
    assert audio_stream.codec_context.layout.name == 'stereo'
    wanted = {}
    for index, cue in enumerate(timeline['captions'], 1):
        number = round((cue['start'] + cue['end']) / 2 * 30)
        wanted.setdefault(number, []).append(('caption', index))
    for shot in timeline['shots']:
        for label, frame_number in [('start', shot['start_frame'] + 2), ('middle', shot['start_frame'] + shot['frames'] // 2), ('end', shot['start_frame'] + shot['frames'] - 3)]:
            wanted.setdefault(frame_number, []).append((label, shot['id']))
    wanted.setdefault(timeline['body_frames'] + 45, []).append(('ending', 1))
    decoded = 0
    for index, frame in enumerate(container.decode(video=0)):
        decoded += 1
        if index in wanted:
            image = frame.to_image().convert('RGB')
            for label, number in wanted[index]:
                image.save(cache / f'review/{label}_{number:03d}_03.png')
    assert decoded == timeline['total_frames'], (decoded, timeline['total_frames'])
    container.close()
    background = av.open(str(cache / 'background_03.mp4'))
    for index, frame in enumerate(background.decode(video=0)):
        if index in wanted:
            image = frame.to_image().convert('RGB')
            for label, number in wanted[index]:
                if label == 'caption':
                    image.save(cache / f'review/caption_{number:03d}_base_03.png')
    background.close()
    caption_bounds = []
    for index, cue in enumerate(timeline['captions'], 1):
        frame = np.asarray(Image.open(cache / f'review/caption_{index:03d}_03.png').convert('RGB'))
        base_frame = np.asarray(Image.open(cache / f'review/caption_{index:03d}_base_03.png').convert('RGB'))
        expected_box = [min(box[0] for box in cue['bounds']), min(box[1] for box in cue['bounds']), max(box[2] for box in cue['bounds']), max(box[3] for box in cue['bounds'])]
        left, top, right, bottom = max(0, expected_box[0] - 40), max(0, expected_box[1] - 60), min(1080, expected_box[2] + 40), min(1920, expected_box[3] + 40)
        crop = frame[top:bottom, left:right]
        reference_crop = base_frame[top:bottom, left:right]
        difference = np.max(np.abs(crop.astype(np.int16) - reference_crop.astype(np.int16)), axis=2)
        glyphs = (np.min(crop, axis=2) > 215) & ((np.max(crop, axis=2) - np.min(crop, axis=2)) < 25) & (difference > 40)
        y, x = np.nonzero(glyphs)
        assert len(x) > 100, (index, cue)
        box = [int(x.min()) + left - 8, int(y.min()) + top - 8, int(x.max()) + left + 9, int(y.max()) + top + 9]
        assert box[0] >= 100 and box[2] <= 880 and box[1] >= 300 and box[3] <= 1220, (index, box, cue['lines'])
        caption_bounds.append({'caption': index, 'lines': cue['lines'], 'rendered_bounds_including_outline_shadow_allowance': box, 'inside_safe_area': True})
    speech, rate = sf.read(root / 'audio/narrator_normalized_03.wav', dtype='float32')
    width = round(.02 * rate)
    count = len(speech) // width
    levels = np.sqrt(np.mean(speech[:count * width].reshape(count, width) ** 2, axis=1))
    gaps = []
    start = None
    for index in range(len(levels) + 1):
        quiet = bool(levels[index] < .003) if index < len(levels) else False
        if quiet and start is None:
            start = index
        elif not quiet and start is not None:
            if (index - start) * .02 >= 2:
                gaps.append({'start': start * .02, 'end': index * .02})
            start = None
    generation = json.loads((base / '.tools/qwen3_runs/EP40_narrator_continuous_03/generation.json').read_text(encoding='utf-8'))
    assert 'voice_narrator_new_04.wav' in generation['reference_audio']
    assert generation['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base' and not generation['post_synthesis_speed_change']
    report = {'video': str(video), 'bytes': video.stat().st_size, 'duration_seconds': timeline['duration'], 'video_codec': 'h264', 'audio_codec': 'aac', 'resolution': [1080, 1920], 'fps': 30, 'decoded_frames': decoded, 'decode_errors': False, 'scene_count': 3, 'shot_count': 6, 'all_caption_frames_inside_safe_area': True, 'caption_bounds': caption_bounds, 'text_similarity': alignment['text_similarity'], 'asr_differences': alignment['differences'], 'comma_waveform_reviews': alignment['comma_reviews'], 'narration_silences_at_least_two_seconds': gaps, 'model': generation['model'], 'voice_origin': 'new VoiceDesign seed 40531; no previous reference reused', 'old_voice_reused': False, 'continuous_audio_preserved': True, 'post_synthesis_speed_change': False, 'direct_audio_listening': False, 'speech_review_scope': 'ASR and waveform analysis; audio playback was emitted but the agent cannot directly perceive audio in this session', 'visual_review_status': 'rendered frames exported; pending individual visual inspection'}
    (cache / 'verification_03.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EP40 출력 규격과 모든 자막 프레임을 검사하는 단계 :: ', report['bytes'], report['duration_seconds'], len(caption_bounds), report['text_similarity'], gaps, flush=True)

if options.stage == 'publish':
    timeline = json.loads((cache / 'timeline_03.json').read_text(encoding='utf-8'))
    report = json.loads((cache / 'verification_03.json').read_text(encoding='utf-8'))
    title = html.escape(project['title'])
    page = '<!doctype html>\n<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><style>body{margin:0;background:#10171d;color:#edf2f4;font:16px "Malgun Gothic",sans-serif}main{max-width:920px;margin:32px auto;padding:0 20px}h1{font-size:23px;line-height:1.5}a{color:#b9d9eb}video{display:block;max-width:100%;width:405px;border-radius:8px;background:#000}img{display:block;width:270px;max-width:100%;border-radius:8px}.grid{display:flex;gap:28px;flex-wrap:wrap}p{line-height:1.7}.note{font-size:13px;color:#aab7bf}</style><main><h1>' + title + '</h1><p>몸은 반쪽인데, 일상은 계속된다</p><div class="grid"><section><video controls playsinline preload="metadata" poster="' + project['exports']['thumbnail'] + '"><source src="' + project['exports']['video'] + '" type="video/mp4"></video><p><a download href="' + project['exports']['video'] + '">영상 다운로드</a></p></section><section><a href="' + project['exports']['thumbnail'] + '"><img src="' + project['exports']['thumbnail'] + '" alt="EP40 반쪽고양이 조시 썸네일"></a><p><a download href="' + project['exports']['thumbnail'] + '">썸네일 다운로드</a></p><p><a download href="subtitles_03.srt">한국어 자막</a><br><a download href="audio_mix_03.mp3">완성 음성</a><br><a href="upload_text_01.txt">업로드 제목·설명</a></p></section></div><p>' + f"{timeline['duration']:.2f}초 · 1080×1920 · 30FPS · {report['bytes'] / 1_000_000:.2f}MB" + '</p><p class="note">음성: 로컬 Qwen3-TTS 1.7B · 이번 회차에서 새로 설계한 음색 · 전체 원고 연속 합성 · 합성 후 속도 변경 없음</p><p class="note">음성 검수: 원고 대조·자동 인식·파형·발화 시각 확인. 이 세션에서는 에이전트의 직접 청취 검수는 수행하지 못했습니다.</p><p class="note">원작 <a href="https://scp-wiki.wikidot.com/scp-529">SCP-529</a> — Unknown Author · <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a><br>장면은 새로 생성한 실사 이미지 기반 각색입니다.</p></main></html>\n'
    page = page.replace('</main>', '<p class="note"><a href="../source_script_03.md">제공 대본</a> · <a href="../prompts/image_prompts_03.json">내장 image_gen 이미지 프롬프트</a> · <a href="../.production/rebuild_03/verification_03.json">제작 검수 기록</a></p></main>')
    (exports / '00_LATEST.html').write_text(page, encoding='utf-8')
    print('EP40 재생 페이지를 저장하는 단계 :: ', exports / '00_LATEST.html', flush=True)
