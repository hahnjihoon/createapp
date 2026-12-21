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

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[2]
CACHE = ROOT / '.production/revision_05'
EXPORTS = ROOT / 'exports'
FFMPEG = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
VIDEO = EXPORTS / 'SCP3456_EP12_documentary_02.mp4'
parser = argparse.ArgumentParser()
parser.add_argument('--stage', choices=['prepare', 'preflight', 'sound', 'encode', 'verify', 'publish'], required=True)
options = parser.parse_args()
CACHE.mkdir(parents=True, exist_ok=True)

if options.stage == 'prepare':
    from PIL import ImageFont

    assert (CACHE / 'synthesis_complete_05.json').exists()
    units = json.loads((CACHE / 'accepted_units_05.json').read_text(encoding='utf-8'))
    source_scenes = json.loads((ROOT / 'script/scenes_01.json').read_text(encoding='utf-8'))
    old = json.loads((ROOT / '.production/revision_01/timeline_01.json').read_text(encoding='utf-8'))
    unit_audio, unit_edges = [], []
    for unit in units:
        decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', unit['raw_wave'], '-f', 'f32le', '-ar', '24000', '-ac', '1', 'pipe:1'], capture_output=True, check=True)
        samples = np.frombuffer(decoded.stdout, dtype='<f4').copy()
        assert len(samples) == unit['raw_samples']
        ending_review = json.loads((ROOT / f"audio/cloned_units_05/unit_{unit['unit']:03}.review.json").read_text(encoding='utf-8'))
        if 'complete_target_cut_sample' in ending_review:
            cut = ending_review['complete_target_cut_sample']
            assert cut / 24000 >= ending_review['speech_last'] + .02
            assert cut / 24000 < ending_review['context_first_seconds']
            context = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', unit['generation_raw_wave'], '-f', 'f32le', '-ar', '24000', '-ac', '1', 'pipe:1'], capture_output=True, check=True)
            original = np.frombuffer(context.stdout, dtype='<f4')
            assert np.array_equal(samples[:cut], original[:cut]), unit['unit']
            assert np.max(np.abs(samples[cut:])) == 0
        else:
            assert unit.get('complete_quiet_ending_reused')
            assert float(np.sqrt(np.mean(samples[-1200:].astype(np.float64) ** 2))) < 10 ** (-50 / 20)
        frame = 120
        energy = np.sqrt(np.mean(samples[:len(samples) // frame * frame].reshape(-1, frame).astype(np.float64) ** 2, axis=1))
        active = np.where(energy > 10 ** (-50 / 20))[0]
        assert len(active)
        unit_audio.append(samples)
        unit_edges.append({'leading_quiet': active[0] * .005, 'trailing_quiet': len(samples) / 24000 - (active[-1] + 1) * .005})
    cursor, parts, sentences, unit_positions, pause_records = 0, [], [], [], []
    scene_pause_seconds = {2: .75, 3: .55, 4: .80, 5: .85, 6: .60, 7: .70, 8: .65, 9: .70, 10: .60, 11: .45, 12: .65, 13: .55, 14: .85, 15: .70, 16: .55, 17: .90, 18: .60, 19: .65, 20: .80, 21: .90}
    dramatic_pauses = {(5, 3): .65, (12, 1): .60, (14, 3): .80, (17, 2): .85, (18, 2): .65, (19, 4): .70}
    seen_sentences, internal_pause_records = {}, []
    for unit_index, unit in enumerate(units):
        metadata = ROOT / f"audio/cloned_units_05/unit_{unit['unit']:03}.review.json"
        review = json.loads(metadata.read_text(encoding='utf-8'))
        assert review['passed'] and review['ending_complete_automatic']
        raw = Path(unit['raw_wave'])
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == unit['raw_sha256']
        samples = unit_audio[unit_index]
        assert len(samples) == unit['raw_samples']
        expected, observed, starts, ends = '', '', [], []
        for sentence in unit['sentences']:
            expected += re.sub('[^가-힣a-z0-9]', '', sentence.lower())
        for segment in review['segments']:
            for word in segment['words']:
                text = word['text'].lower()
                for before, after in [('scp', '에스씨피'), ('3456', '삼사오육'), ('에스시피', '에스씨피'), ('삼천사백오십육', '삼사오육'), ('삼사오륙', '삼사오육'), ('14', '열네')]:
                    text = text.replace(before, after)
                text = re.sub('[^가-힣a-z0-9]', '', text)
                for index, letter in enumerate(text):
                    observed += letter
                    starts.append(word['start'] + (word['end'] - word['start']) * index / len(text))
                    ends.append(word['start'] + (word['end'] - word['start']) * (index + 1) / len(text))
        comparison = difflib.SequenceMatcher(None, expected, observed, autojunk=False)
        a_indices, b_indices = [], []
        for block in comparison.get_matching_blocks():
            a_indices.extend(range(block.a, block.a + block.size))
            b_indices.extend(range(block.b, block.b + block.size))
        mapped_starts = np.interp(np.arange(len(expected)), a_indices, np.asarray(starts)[b_indices])
        mapped_ends = np.interp(np.arange(len(expected)), a_indices, np.asarray(ends)[b_indices])
        local_cursor, insertions = 0, []
        previous_count = seen_sentences.get(unit['scene'], 0)
        for local_index, sentence in enumerate(unit['sentences']):
            local_cursor += len(re.sub('[^가-힣a-z0-9]', '', sentence.lower()))
            sentence_number = previous_count + local_index + 1
            wanted = dramatic_pauses.get((unit['scene'], sentence_number))
            if wanted and local_index + 1 < len(unit['sentences']):
                first = max(0, math.ceil((float(mapped_ends[local_cursor - 1]) + .02) / .005))
                last = min(len(samples) // 120, math.floor((float(mapped_starts[local_cursor]) - .02) / .005))
                if last - first >= 6:
                    energy = np.sqrt(np.mean(samples[first * 120:last * 120].reshape(-1, 120).astype(np.float64) ** 2, axis=1))
                    quiet = np.pad((energy < 10 ** (-48 / 20)).astype(np.int8), (1, 1))
                    edges = np.diff(quiet)
                    spans = [(a + first, b + first) for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0]) if b - a >= 6]
                    if spans:
                        a, b = max(spans, key=lambda v: v[1] - v[0])
                        extra = max(0, round((wanted - (b - a) * .005) * 24000))
                        if extra:
                            cut = round((a + b) / 2) * 120
                            insertions.append((cut, extra))
                            internal_pause_records.append({'scene': unit['scene'], 'after_sentence': sentence_number, 'unit': unit['unit'], 'source_cut_sample': cut, 'added_quiet_seconds': extra / 24000, 'speech_samples_removed': 0, 'inserted_inside_verified_sentence_pause': True})
        for cut, extra in sorted(insertions, reverse=True):
            mapped_starts += (mapped_starts >= cut / 24000) * (extra / 24000)
            mapped_ends += (mapped_ends >= cut / 24000) * (extra / 24000)
            samples = np.concatenate([samples[:cut], np.zeros(extra, dtype=np.float32), samples[cut:]])
        seen_sentences[unit['scene']] = previous_count + len(unit['sentences'])
        at = 0
        for sentence in unit['sentences']:
            count = len(re.sub('[^가-힣a-z0-9]', '', sentence.lower()))
            sentences.append({'scene': unit['scene'], 'text': sentence.replace('에스씨피 삼사오육', 'SCP-3456'), 'start': float(mapped_starts[at]) + cursor / 24000, 'end': float(mapped_ends[at + count - 1]) + cursor / 24000, 'character_starts': (mapped_starts[at:at + count] + cursor / 24000).tolist(), 'character_ends': (mapped_ends[at:at + count] + cursor / 24000).tolist()})
            at += count
        unit_positions.append({'unit': unit['unit'], 'scene': unit['scene'], 'first_sample': cursor, 'last_sample': cursor + len(samples), 'source_samples': len(unit_audio[unit_index]), 'added_internal_pause_samples': len(samples) - len(unit_audio[unit_index]), 'source_sha256': unit['raw_sha256'], 'all_source_samples_preserved': True, 'fade_out': False, 'crossfade': False})
        parts.append(samples)
        cursor += len(samples)
        if unit_index + 1 < len(units):
            next_unit = units[unit_index + 1]
            desired = .45 if next_unit['scene'] == unit['scene'] else scene_pause_seconds[next_unit['scene']]
            desired = max(desired, dramatic_pauses.get((unit['scene'], seen_sentences[unit['scene']]), 0))
            existing = unit_edges[unit_index]['trailing_quiet'] + unit_edges[unit_index + 1]['leading_quiet']
            extra = max(0, round((desired - existing) * 24000))
            if extra:
                parts.append(np.zeros(extra, dtype=np.float32))
                cursor += extra
            pause_records.append({'after_unit': unit['unit'], 'scene_transition': next_unit['scene'] != unit['scene'], 'existing_quiet_seconds': existing, 'added_quiet_seconds': extra / 24000, 'resulting_quiet_seconds': existing + extra / 24000, 'speech_samples_removed': 0})
    for scene in source_scenes:
        spoken = [s['text'] for s in sentences if s['scene'] == scene['scene']]
        assert spoken == scene['sentences'], (scene['scene'], spoken)
    combined = np.concatenate(parts)
    raw = ROOT / 'audio/narration_raw_05.wav'
    if not raw.exists():
        subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0', '-c:a', 'pcm_f32le', str(raw)], input=combined.astype('<f4').tobytes(), check=True)
    prepared = ROOT / 'audio/narration_prepared_05.wav'
    stereo = 'pan=stereo|c0=c0|c1=c0'
    analysis = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(raw), '-af', stereo + ',loudnorm=I=-17:TP=-2:LRA=9:print_format=json', '-f', 'null', 'NUL'], capture_output=True, text=True, encoding='utf-8', check=True)
    measurement = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}') + 1])
    normalization = stereo + f',loudnorm=I=-17:TP=-2:LRA=9:measured_I={measurement["input_i"]}:measured_TP={measurement["input_tp"]}:measured_LRA={measurement["input_lra"]}:measured_thresh={measurement["input_thresh"]}:offset={measurement["target_offset"]}:linear=true'
    if not prepared.exists():
        subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(raw), '-af', normalization, '-ar', '24000', '-ac', '2', '-c:a', 'pcm_s24le', str(prepared)], check=True)
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(prepared), '-f', 'f32le', '-ar', '24000', '-ac', '2', 'pipe:1'], capture_output=True, check=True)
    prepared_samples = len(decoded.stdout) // 8
    assert abs(prepared_samples - len(combined)) <= 1
    offset = 2.0 - sentences[0]['start']
    assert offset >= 0
    for sentence in sentences:
        sentence['start'] += offset
        sentence['end'] += offset
        sentence['character_starts'] = [v + offset for v in sentence['character_starts']]
        sentence['character_ends'] = [v + offset for v in sentence['character_ends']]
    body_frames = math.ceil((len(combined) / 24000 + offset + .60) * 30)
    total_frames = body_frames + 450
    mapping = {
        1: [(1, 1), (2, 3), (3, 5), (6, 8)],
        2: [(1, 1), (2, 3), (3, 5), (4, 6), (6, 8)],
        3: [(1, 1), (2, 3), (4, 6), (6, 8)],
        4: [(1, 1), (2, 3), (3, 5), (4, 7)],
        5: [(1, 1), (2, 3), (4, 5), (5, 6)],
        6: [(1, 1), (2, 3), (3, 6), (4, 8)],
        7: [(1, 3), (2, 5), (5, 8), (7, 6)],
        8: [(1, 1), (2, 3), (3, 5), (5, 6), (6, 8)],
        9: [(1, 1), (2, 3), (5, 6)],
        10: [(1, 1), (3, 3), (5, 5)],
        11: [(1, 1), (3, 4), (4, 7), (5, 13), (6, 10)],
        12: [(1, 1), (2, 4), (4, 10), (5, 7), (6, 13)],
        13: [(1, 1), (2, 4), (3, 10), (5, 13)],
        14: [(1, 1), (2, 4), (3, 7), (4, 11), (5, 13)],
        15: [(1, 1), (2, 7), (3, 13), (4, 10)],
        16: [(1, 1), (2, 7), (4, 10), (6, 13)],
        17: [(1, 1), (2, 4), (4, 13), (5, 10), (6, 7)],
        18: [(1, 1), (2, 4), (3, 7), (5, 10), (6, 13)],
        19: [(1, 1), (2, 8), (3, 13), (5, 10)],
        20: [(1, 1), (3, 5), (4, 3), (5, 8), (6, 6)],
        21: [(1, 3), (2, 4), (4, 5)],
    }
    shots, scenes = [], []
    for scene in source_scenes:
        selected_sentences = [s for s in sentences if s['scene'] == scene['scene']]
        start = 0 if scene['scene'] == 1 else math.ceil(selected_sentences[0]['start'] * 30)
        scenes.append({'scene': scene['scene'], 'start': start / 30, 'title': scene['title']})
        for number, (sentence_number, cut_number) in enumerate(mapping[scene['scene']]):
            key = f"scene_{scene['scene']:02}_cut_{cut_number:02}"
            shot = next(s for s in old['shots'] if s['id'] == key or s['id'].startswith(key + '_v'))
            assert hashlib.sha256((ROOT / shot['source']).read_bytes()).hexdigest() == shot['source_sha256']
            assert Path(shot['image']).is_file()
            first = start if number == 0 else math.ceil(selected_sentences[sentence_number - 1]['start'] * 30)
            shots.append({**shot, 'first': first, 'sentence_number': sentence_number, 'camera_motion': 'static', 'zoom': 1.0})
    for index, shot in enumerate(shots):
        shot['last'] = shots[index + 1]['first'] if index + 1 < len(shots) else body_frames
        assert shot['last'] > shot['first']
    for index, scene in enumerate(scenes):
        scene['end'] = scenes[index + 1]['start'] if index + 1 < len(scenes) else body_frames / 30
    font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 188)
    captions = []
    for sentence in sentences:
        text = ' '.join(re.sub('[^가-힣A-Za-z0-9 -]', '', sentence['text']).split())
        words = re.findall(r'열네 명\S*|두 명\S*|한 명씩|두 사람\S*|에단과 노라\S*|제1차 세계대전\S*|\S+', text)
        groups, group = [], []
        for word in words:
            candidate = group + [word]
            layouts = [1] if font.getlength(' '.join(candidate)) * .75 + 32 <= 3400 else []
            for split in range(1, len(candidate)):
                if max(font.getlength(' '.join(candidate[:split])), font.getlength(' '.join(candidate[split:]))) * .75 + 32 <= 3400:
                    layouts.append(2)
            if layouts:
                group = candidate
            else:
                assert len(group) > 1
                groups.append(group)
                group = [word]
        if group:
            groups.append(group)
        if len(groups) > 1 and len(groups[-1]) == 1:
            groups[-1].insert(0, groups[-2].pop())
        meaning_boundaries = {
            '밖에서는 발굽 소리가': '밖에서는 발굽 소리가 한동안 이어졌고',
            '채석장까지는 멀지': '채석장까지는 멀지 않았지만',
            '에단은 이동 속도를': '에단은 이동 속도를 가장 느린 사람에게 맞추고',
            '노라는 출입구마다': '노라는 출입구마다 주변의 진동을 확인하며',
            '다리의 서쪽 진입로에는': '다리의 서쪽 진입로에는 쓰러진 나무와 토사가 쌓여 있었지만',
            '재단은 목격자들을': '재단은 목격자들을 담수에서 가까운 보호 시설로 옮기고',
        }
        for prefix, boundary in meaning_boundaries.items():
            if len(groups) > 1 and text.startswith(prefix):
                split = next(k for k in range(1, len(words)) if ' '.join(words[:k]) == boundary)
                assert ' '.join(words[:split]) == boundary
                groups = [words[:split], words[split:]]
        at = 0
        for group in groups:
            layouts = []
            if font.getlength(' '.join(group)) * .75 + 32 <= 3400:
                layouts.append((' '.join(group), 0))
            for split in range(1, len(group)):
                lines = [' '.join(group[:split]), ' '.join(group[split:])]
                widths = [font.getlength(line) * .75 + 32 for line in lines]
                if max(widths) <= 3400:
                    layouts.append(('\n'.join(lines), abs(widths[0] - widths[1])))
            assert layouts
            display = min(layouts, key=lambda v: v[1])[0]
            count = len(re.sub('[^가-힣a-z0-9]', '', ' '.join(group).lower().replace('scp-3456', '에스씨피삼사오육')))
            captions.append({'scene': sentence['scene'], 'text': display, 'start': max(0, sentence['character_starts'][at] - .03), 'end': sentence['character_ends'][at + count - 1] + .18})
            at += count
        assert at == len(sentence['character_starts'])
    for i in range(len(captions) - 1):
        captions[i]['end'] = min(captions[i]['end'], captions[i + 1]['start'])
    style = (ROOT / 'exports/SCP3456_EP12_subtitles_01.ass').read_text(encoding='utf-8').split('[Events]')[0]
    ass = style + '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    srt = ''
    for i, caption in enumerate(captions, 1):
        ass_times, srt_times = [], []
        for value in [caption['start'], caption['end']]:
            assert value >= 0
            cs = round(value * 100)
            h, cs = divmod(cs, 360000)
            m, cs = divmod(cs, 6000)
            s, cs = divmod(cs, 100)
            ass_times.append(f'{h}:{m:02}:{s:02}.{cs:02}')
            ms = round(value * 1000)
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            s, ms = divmod(ms, 1000)
            srt_times.append(f'{h:02}:{m:02}:{s:02},{ms:03}')
        assert caption['end'] > caption['start']
        ass += f'Dialogue: 1,{ass_times[0]},{ass_times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
        srt += f'{i}\n{srt_times[0]} --> {srt_times[1]}\n' + caption['text'] + '\n\n'
    (EXPORTS / 'SCP3456_EP12_subtitles_02.ass').write_text(ass, encoding='utf-8')
    (EXPORTS / 'SCP3456_EP12_subtitles_02.srt').write_text(srt, encoding='utf-8')
    concat = 'ffconcat version 1.0\n'
    for shot in shots:
        concat += "file '" + Path(shot['image']).resolve().as_posix() + "'\noption framerate 30\n" + f"duration {(shot['last'] - shot['first']) / 30:.9f}\n"
    concat += "file '" + Path(shots[-1]['image']).resolve().as_posix() + "'\noption framerate 30\n"
    (CACHE / 'shots.ffconcat').write_text(concat, encoding='utf-8')
    record = {'method': 'generate_voice_clone', 'model': 'Qwen/Qwen3-TTS-12Hz-1.7B-Base', 'model_revision': 'fd4b254389122332181a7c3db7f27e918eec64e3', 'seed': 35, 'reference_audio': 'references/scp1861_voice_05/reference_voice_05.wav', 'clone_prompt_sha256': units[0]['clone_prompt_sha256'], 'tempo_factor': 1.0, 'pitch_changed': False, 'narration_fade_out': False, 'narration_crossfade': False, 'source_samples_preserved': True, 'unit_positions': unit_positions, 'atmospheric_pauses': pause_records, 'internal_sentence_pauses': internal_pause_records, 'source_duration_seconds': len(combined) / 24000, 'prepared_duration_seconds': prepared_samples / 24000, 'normalization': normalization, 'normalization_measurement': measurement, 'accepted_synthesis_records': '.production/revision_05/accepted_units_05.json', 'direct_audio_listening': False}
    (ROOT / 'audio/generation_05.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    timeline = {'duration': total_frames / 30, 'body_frames': body_frames, 'total_frames': total_frames, 'ending_frames': 450, 'shots': shots, 'scenes': scenes, 'sentences': sentences, 'captions': captions, 'voice': str(prepared), 'voice_sha256': hashlib.sha256(prepared.read_bytes()).hexdigest(), 'audio_delay': offset, 'voice_seconds': prepared_samples / 24000, 'tempo_factor': 1.0, 'narration_start_seconds': 2.0, 'narration_crossfade': False, 'narration_fade_out': False, 'all_original_voice_samples_preserved': True, 'cuts_at_sentence_starts': True, 'caption_font_size': 188}
    (CACHE / 'timeline_05.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding='utf-8')
    voice_export = EXPORTS / 'SCP3456_narration_05.mp3'
    if not voice_export.exists():
        subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(prepared), '-c:a', 'libmp3lame', '-b:a', '128k', str(voice_export)], check=True)
    print('말끝과 호흡 전체에 맞춰 화면 길이를 확정하는 단계 :: ', timeline['duration'], len(shots), len(captions), flush=True)

if options.stage == 'preflight':
    from PIL import Image

    timeline = json.loads((CACHE / 'timeline_05.json').read_text(encoding='utf-8'))
    style = (EXPORTS / 'SCP3456_EP12_subtitles_02.ass').read_text(encoding='utf-8').split('[Events]')[0]
    ass = style + '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    for index, caption in enumerate(timeline['captions']):
        times = []
        for value in [index, index + 1]:
            h, seconds = divmod(value, 3600)
            m, seconds = divmod(seconds, 60)
            times.append(f'{h}:{m:02}:{seconds:02}.00')
        ass += f'Dialogue: 1,{times[0]},{times[1]},Default,,0,0,0,,' + caption['text'].replace('\n', '\\N') + '\n'
    mask_ass = CACHE / 'caption_bounds_05.ass'
    mask_ass.write_text(ass, encoding='utf-8')
    escaped = mask_ass.resolve().as_posix().replace(':', '\\:')
    command = [str(FFMPEG), '-nostdin', '-v', 'error', '-filter_threads', '2', '-f', 'lavfi', '-i', 'color=c=0x808080:s=3840x2160:r=1', '-vf', f"ass='{escaped}',format=gray", '-frames:v', str(len(timeline['captions'])), '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1']
    bounds, failures = [], []
    mask_folder = CACHE / 'caption_masks_05'
    mask_folder.mkdir(exist_ok=True)
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        for index, caption in enumerate(timeline['captions'], 1):
            data = bytearray()
            while len(data) < 3840 * 2160:
                chunk = process.stdout.read(3840 * 2160 - len(data))
                assert chunk, index
                data.extend(chunk)
            mask = np.frombuffer(data, dtype=np.uint8).reshape(2160, 3840)
            y, x = np.where(np.abs(mask.astype(np.int16) - int(mask[0, 0])) > 2)
            assert len(x), index
            bound = [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1]
            row = {'caption': index, 'text': caption['text'], 'bounds': bound, 'safe': bound[0] >= 180 and bound[1] >= 100 and bound[2] <= 3660 and bound[3] <= 2070 and bound[3] - bound[1] <= 410}
            bounds.append(row)
            Image.fromarray(mask).crop((150, 1500, 3690, 2140)).save(mask_folder / f'caption_{index:03}.png')
            if not row['safe']:
                failures.append(row)
        assert process.wait() == 0
    (CACHE / 'caption_bounds_05.json').write_text(json.dumps({'font_size': 188, 'captions': bounds, 'all_safe': not failures, 'failures': failures}, ensure_ascii=False, indent=2), encoding='utf-8')
    assert not failures, failures
    print('실제 글꼴로 모든 자막의 안전영역을 확인하는 단계 :: ', len(bounds), flush=True)

if options.stage == 'sound':
    subprocess.run([str(BASE / '.tools/media/Scripts/python.exe'), '-X', 'utf8', str(ROOT / 'soundscape_05.py')], check=True)

if options.stage == 'encode':
    timeline = json.loads((CACHE / 'timeline_05.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(Path(timeline['voice']).read_bytes()).hexdigest() == timeline['voice_sha256']
    body = timeline['body_frames'] / 30
    subtitle = (EXPORTS / 'SCP3456_EP12_subtitles_02.ass').resolve().as_posix().replace(':', '\\:')
    body_path = CACHE / 'body_encoded_05.mp4'
    if not body_path.exists():
        command = [str(FFMPEG), '-nostdin', '-n', '-v', 'warning', '-filter_threads', '3', '-progress', str(CACHE / 'encode_progress_05.txt'), '-stats_period', '5', '-f', 'concat', '-safe', '0', '-i', str(CACHE / 'shots.ffconcat'), '-vf', f"format=yuv420p,fps=30,trim=duration={body},setpts=PTS-STARTPTS,setsar=1,ass='{subtitle}'", '-an', '-frames:v', str(timeline['body_frames']), '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20', '-b:v', '12M', '-maxrate', '20M', '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8', '-pix_fmt', 'yuv420p', '-g', '60', '-r', '30', str(body_path)]
        with (CACHE / 'encode_05.log').open('w', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=log, check=True)
    ending = CACHE / 'ending_encoded_05.mp4'
    if not ending.exists():
        subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(ROOT / 'clips/ending_15s_01.mp4'), '-an', '-frames:v', '450', '-c:v', 'h264_nvenc', '-preset', 'p4', '-cq', '20', '-b:v', '12M', '-pix_fmt', 'yuv420p', '-g', '60', '-r', '30', str(ending)], check=True)
    concat_path = CACHE / 'final_clips_05.ffconcat'
    concat_path.write_text("ffconcat version 1.0\nfile '" + body_path.resolve().as_posix() + "'\nfile '" + ending.resolve().as_posix() + "'\n", encoding='utf-8')
    if not VIDEO.exists():
        with (CACHE / 'mux_05.log').open('w', encoding='utf-8') as log:
            subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', str(concat_path), '-i', str(CACHE / 'final_mix_05.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', str(timeline['duration']), '-movflags', '+faststart', str(VIDEO)], stdout=log, stderr=log, check=True)
    print('정상 속도와 완전한 문장 끝을 보존한 영상을 저장하는 단계 :: ', VIDEO, VIDEO.stat().st_size, flush=True)

if options.stage == 'verify':
    import av
    from PIL import Image, ImageDraw

    timeline = json.loads((CACHE / 'timeline_05.json').read_text(encoding='utf-8'))
    review = CACHE / 'review_05'
    review.mkdir(exist_ok=True)
    requested = {}
    for shot in timeline['shots']:
        for position, at in [('start', shot['first']), ('middle', (shot['first'] + shot['last']) // 2), ('end', shot['last'] - 1)]:
            requested.setdefault(at, []).append(('shot', shot['id'] + '_' + position))
    for index, caption in enumerate(timeline['captions'], 1):
        requested.setdefault(round((caption['start'] + caption['end']) * 15), []).append(('caption', f'caption_{index:03}'))
    for at in [0, 30, 60, 90, timeline['body_frames'], timeline['body_frames'] + 60, timeline['total_frames'] - 1]:
        requested.setdefault(at, []).append(('opening_ending', f'frame_{at:06}'))
    with av.open(str(VIDEO)) as c:
        stream = c.streams.video[0]
        assert (stream.width, stream.height, float(stream.average_rate), stream.codec_context.name) == (3840, 2160, 30, 'h264')
        stream.thread_type = 'AUTO'
        stream.thread_count = 6
        count = 0
        for number, frame in enumerate(c.decode(stream)):
            count += 1
            if number in requested:
                picture = frame.to_image()
                for kind, name in requested[number]:
                    if kind == 'caption':
                        picture.crop((170, 1580, 3670, 2140)).save(review / (name + '.jpg'), quality=96)
                    else:
                        picture.resize((1280, 720), Image.Resampling.LANCZOS).save(review / (name + '.jpg'), quality=96)
        assert count == timeline['total_frames'], (count, timeline['total_frames'])
    with av.open(str(VIDEO)) as c:
        a = c.streams.audio[0]
        assert a.codec_context.name == 'aac' and a.codec_context.sample_rate == 48000 and a.codec_context.channels == 2
        audio_frames, peak = 0, 0.0
        for frame in c.decode(audio=0):
            audio_frames += 1
            values = frame.to_ndarray()
            assert np.isfinite(values).all()
            peak = max(peak, float(np.abs(values).max()))
    for shot in timeline['shots']:
        sheet = Image.new('RGB', (1280, 2196))
        draw = ImageDraw.Draw(sheet)
        for index, position in enumerate(['start', 'middle', 'end']):
            draw.text((8, index * 732 + 1), shot['id'] + ' ' + position, fill='white')
            sheet.paste(Image.open(review / (shot['id'] + '_' + position + '.jpg')), (0, index * 732 + 12))
        sheet.save(review / (shot['id'] + '_positions.jpg'), quality=96)
    for first in range(0, len(timeline['captions']), 6):
        sheet = Image.new('RGB', (1750, min(6, len(timeline['captions']) - first) * 300))
        draw = ImageDraw.Draw(sheet)
        for index in range(min(6, len(timeline['captions']) - first)):
            picture = Image.open(review / f'caption_{first + index + 1:03}.jpg').resize((1750, 280))
            draw.text((8, index * 300), str(first + index + 1), fill='white')
            sheet.paste(picture, (0, index * 300 + 20))
        sheet.save(review / f'caption_page_{first // 6 + 1:02}.jpg', quality=96)
    result = {'video': str(VIDEO), 'duration': timeline['duration'], 'bytes': VIDEO.stat().st_size, 'decoded_video_frames': count, 'decoded_audio_frames': audio_frames, 'audio_peak': peak, 'full_decode_passed': True, 'visual_review_complete': False, 'direct_audio_listening': False, 'narration_samples_removed': 0, 'narration_crossfade': False, 'tempo_factor': 1.0, 'review_directory': str(review)}
    (CACHE / 'verification_05.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('최종 영상 전체와 음향을 디코딩하는 단계 :: ', count, audio_frames, peak, flush=True)

if options.stage == 'publish':
    timeline = json.loads((CACHE / 'timeline_05.json').read_text(encoding='utf-8'))
    review = json.loads((CACHE / 'verification_05.json').read_text(encoding='utf-8'))
    assert review['full_decode_passed'] and review['visual_review_complete']
    assert json.loads((CACHE / 'caption_bounds_05.json').read_text(encoding='utf-8'))['all_safe']
    generation = json.loads((ROOT / 'audio/generation_05.json').read_text(encoding='utf-8'))
    speaker = json.loads((ROOT / 'audio/speaker_consistency_05.json').read_text(encoding='utf-8'))
    assert speaker['full_duration_covered'] and not speaker['manual_followup_required']
    old_page = (EXPORTS / '00_LATEST.html').read_text(encoding='utf-8')
    if not (CACHE / 'previous_latest.html').exists():
        (CACHE / 'previous_latest.html').write_text(old_page, encoding='utf-8')
    shutil.copy2(EXPORTS / 'upload_text_02.txt', EXPORTS / 'upload_text_01.txt')
    title = next(line for line in (EXPORTS / 'upload_text_01.txt').read_text(encoding='utf-8').splitlines() if '| SCP-3456' in line)
    page = old_page.replace('SCP3456_EP12_documentary_01.mp4', 'SCP3456_EP12_documentary_02.mp4').replace('SCP3456_EP12_subtitles_01.srt', 'SCP3456_EP12_subtitles_02.srt')
    if 'SCP3456_narration_05.mp3' not in page:
        page = page.replace('</nav>', '<a href="SCP3456_narration_05.mp3" download>나레이션 다운로드</a></nav>')
    if 'Kevin MacLeod' not in page:
        page = page.replace('</footer>', '<br>음악: Kevin MacLeod — Long Note Two · Ossuary 6 - Air · Ossuary 7 - Resolve / <a href="https://incompetech.com/">incompetech.com</a> / <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> / 장면에 맞게 발췌 및 편집<br>SCP 재단 로고: far2 및 Aelanna / CC BY-SA 3.0 / <a href="https://scp-wiki.wikidot.com/fragment:foundation-icons-license-box">출처</a></footer>')
    (EXPORTS / '00_LATEST.html').write_text(page, encoding='utf-8')
    record = {'video': str(VIDEO.relative_to(ROOT)), 'voice': 'exports/SCP3456_narration_05.mp3', 'duration': timeline['duration'], 'width': 3840, 'height': 2160, 'fps': 30, 'bytes': VIDEO.stat().st_size, 'tempo_factor': 1.0, 'narration_fade_out': False, 'narration_crossfade': False, 'source_voice_samples_preserved': True, 'scene_length_follows_complete_speech': True, 'source_script_preserved': True, 'voice_generation': generation, 'speaker_automatic': speaker, 'review': review, 'application_or_player_opened': False}
    (ROOT / 'production_record_05.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    (ROOT / 'latest_production.json').write_text(json.dumps({'production_record': 'production_record_05.json', 'video': record['video'], 'voice': record['voice']}, ensure_ascii=False, indent=2), encoding='utf-8')
    status_path = ROOT / 'production_status_01.json'
    status = json.loads(status_path.read_text(encoding='utf-8'))
    if not (CACHE / 'previous_production_status_01.json').exists():
        shutil.copy2(status_path, CACHE / 'previous_production_status_01.json')
    status.update(status='full_video_exported', final_video_completed=True, final_video_exists=True, active_voice_revision=5, active_voice_runner='clone_voice_05.py', full_video_target=record['video'], video=str(VIDEO), duration_seconds=timeline['duration'], voice_method='generate_voice_clone', voice_tempo_factor=1.0, narration_fade_out=False, narration_crossfade=False, complete_speech_preserved=True, completed_production_record='production_record_05.json', remaining=[], application_or_player_opened=False)
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
    print('수정한 완성 영상과 최신 파일 연결을 저장하는 단계 :: ', VIDEO, timeline['duration'], flush=True)
