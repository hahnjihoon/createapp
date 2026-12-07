import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import ImageFont

root = Path(__file__).resolve().parents[2] / 'scp_document/shorts/scp_8461'
project = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sample_rate = 48000
voice = project['voice']
aliases = {
    '2022년 5월 9일': '이천이십이년 오월 구일', '1942년에': '천구백사십이년에',
    'SCP-8461-A라는': '에스씨피 팔사육일 에이라는', 'SCP-8461.': '에스씨피 팔사육일.',
    '2059년의': '이천오십구년의', '4시간의': '네 시간의', 'SCP-682의': '에스씨피 육팔이의',
}
(root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')


async def synthesize():
    semaphore = asyncio.Semaphore(4)

    async def save(source, metadata, spoken):
        if source.exists() and source.stat().st_size >= 1000 and metadata.exists() and metadata.stat().st_size:
            return
        async with semaphore:
            for attempt in range(5):
                try:
                    await edge_tts.Communicate(spoken, voice['name'], rate=voice['rate'],
                                               pitch=voice['pitch'], boundary='WordBoundary',
                                               connect_timeout=12, receive_timeout=22).save(str(source), str(metadata))
                    return
                except Exception as error:
                    if attempt == 4:
                        raise RuntimeError(f'{source.name} 음성 생성 실패') from error
                    await asyncio.sleep(1.5 * (attempt + 1))

    tasks = []
    for scene in project['scenes']:
        for index, text in enumerate(scene['lines'], 1):
            stem = f's{scene["id"]:02d}_l{index:02d}'
            source = root / f'audio/{stem}_source_01.mp3'
            metadata = root / f'.production/{stem}_boundary_01.jsonl'
            spoken = text
            for before, after in aliases.items():
                spoken = spoken.replace(before, after)
            tasks.append((scene['id'], index, text, spoken, source, metadata))
    await asyncio.gather(*(save(source, metadata, spoken) for _, _, _, spoken, source, metadata in tasks))
    return tasks


prepared = {}
for scene_id, index, text, spoken, source, metadata in asyncio.run(synthesize()):
    raw = subprocess.run([ffmpeg, '-v', 'error', '-i', str(source), '-af',
                          'highpass=f=70,lowpass=f=11000,equalizer=f=165:t=q:w=1:g=0.9',
                          '-ar', str(sample_rate), '-ac', '1', '-f', 'f32le', 'pipe:1'],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype='<f4')
    live = np.flatnonzero(np.abs(audio) > .0020)
    first = max(0, int(live[0]) - 1500)
    last = min(len(audio), int(live[-1]) + 2900)
    boundaries = [json.loads(line) for line in metadata.read_text(encoding='utf-8').splitlines() if line.strip()]
    metadata.write_text(''.join(json.dumps(record, ensure_ascii=False) + '\n' for record in boundaries), encoding='utf-8')
    words = [{'start': max(0, (record['offset'] / 10_000_000) - first / sample_rate),
              'end': max(0, (record['offset'] + record['duration']) / 10_000_000 - first / sample_rate),
              'text': record['text']}
             for record in boundaries if record['type'] == 'WordBoundary']
    prepared.setdefault(scene_id, []).append((index, text, spoken, audio[first:last], words))
    print('EP33 문장 음성 생성하는 단계 :: ', scene_id, index, round((last - first) / sample_rate, 3), flush=True)
for scene_id, lines in prepared.items():
    print('EP33 장면 낭독 길이 확인하는 단계 :: ', scene_id, round(sum(len(item[3]) for item in lines) / sample_rate, 3), flush=True)
if '--measure' in sys.argv:
    raise SystemExit(0)

duration = project['duration_seconds']
narration = np.zeros(round(duration * sample_rate), dtype=np.float32)
captions = []
timings = []
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 43)
starts_by_scene = {}
gaps_by_scene = [[1.0, .9, 1.15, .8], [1.05, 1.0], [1, .88, 1.04],
                 [1, 1.0, .85], [.98, .90, 1.04, .92], [.9, 1]]
lead_in = [.08, .29, .12, .26, .46, .17]
tail_out = [.11, .99, .25, .62, .71, .35]
tempo_first = 1.015
phrase_breaks = {(1, 2): 4, (2, 2): 4, (2, 3): 4, (3, 2): 6, (5, 3): 5, (5, 4): 4}
for scene, weights, lead, tail in zip(project['scenes'], gaps_by_scene, lead_in, tail_out):
    clips = []
    tempo = tempo_first if scene['id'] == 1 else 1.0
    for index, text, spoken, audio, words in prepared[scene['id']]:
        if tempo != 1.0:
            raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 'f32le', '-ar', str(sample_rate),
                                  '-ac', '1', '-i', 'pipe:0', '-af', f'atempo={tempo}',
                                  '-f', 'f32le', 'pipe:1'], input=audio.tobytes(),
                                 capture_output=True, check=True).stdout
            audio = np.frombuffer(raw, dtype='<f4')
        clips.append((index, text, spoken, audio, words))
    allocation = scene['end'] - scene['start'] - lead - tail
    gap_pool = allocation - sum(len(audio) / sample_rate for _, _, _, audio, _ in clips)
    assert gap_pool >= 0, (scene['id'], gap_pool)
    gap_scale = gap_pool / sum(weights)
    position = scene['start'] + lead
    scene_lines = []
    for index, text, spoken, audio, words in clips:
        start = round(position * sample_rate)
        end = start + len(audio)
        narration[start:end] = audio
        scene_lines.append({'line': index, 'start': start / sample_rate, 'end': end / sample_rate})
        terms = text.split()
        split = phrase_breaks.get((scene['id'], index))
        edges = [0, split, len(terms)] if split is not None else [0, len(terms)]
        for first, last in zip(edges, edges[1:]):
            text_row = ' '.join(terms[first:last])
            if font.getlength(text_row) <= 716:
                rows = [text_row]
            else:
                options = [(' '.join(terms[first:at]), ' '.join(terms[at:last]))
                           for at in range(first + 1, last)]
                rows = min(options, key=lambda pair: max(map(font.getlength, pair)))
                assert all(font.getlength(row) <= 716 for row in rows), (scene['id'], index, rows)
            # The alternate pronunciations can span more words than the displayed identifiers.
            spoken_prefix = ' '.join(terms[:first])
            spoken_through = ' '.join(terms[:last])
            for before, after in aliases.items():
                spoken_prefix = spoken_prefix.replace(before, after)
                spoken_through = spoken_through.replace(before, after)
            first_word = len(spoken_prefix.split())
            next_word = len(spoken_through.split())
            cue_start = position if first == 0 else position + words[min(first_word, len(words) - 1)]['start'] / tempo
            cue_end = end / sample_rate if last == len(terms) else position + words[min(next_word, len(words) - 1)]['start'] / tempo
            captions.append({'scene': scene['id'], 'line': index, 'start': round(cue_start, 4),
                             'end': round(cue_end, 4), 'text': '\n'.join(rows)})
        position = end / sample_rate + (gap_scale * weights[index - 1] if index <= len(weights) else 0)
    assert abs(position - (scene['end'] - tail)) < .001
    starts_by_scene[scene['id']] = [item['start'] for item in scene_lines]
    timings.append({'scene': scene['id'], 'start': scene['start'], 'end': scene['end'],
                    'rate': voice['rate'], 'tempo': tempo, 'lines': scene_lines})

shot_joins = {
    1: [(2, .31), (3, -.05)], 2: [(2, -.12), (3, -.08)], 3: [(2, 1.92), (3, 2.05)],
    4: [(2, -.10), (3, -.12)], 5: [(2, -.10), (3, -.12), (4, -.15)], 6: [(2, 1.05)],
}
for scene in project['scenes']:
    starts = starts_by_scene[scene['id']]
    middle = [round((starts[line - 1] + offset) * 30) for line, offset in shot_joins[scene['id']]]
    points = [round(scene['start'] * 30), *middle, round(scene['end'] * 30)]
    shots = [shot for shot in project['shots'] if shot['scene'] == scene['id']]
    for shot, first, last in zip(shots, points, points[1:]):
        assert last - first >= 60
        shot.update(start=first / 30, end=last / 30, frames=last - first)

raw = subprocess.run([ffmpeg, '-v', 'error', '-f', 'f32le', '-ar', str(sample_rate), '-ac', '1',
                      '-i', 'pipe:0', '-af', 'loudnorm=I=-17:TP=-2:LRA=7',
                      '-ar', str(sample_rate), '-ac', '1', '-f', 's16le', 'pipe:1'],
                     input=narration.tobytes(), capture_output=True, check=True).stdout
assert len(raw) == len(narration) * 2
with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
    output.setnchannels(1)
    output.setsampwidth(2)
    output.setframerate(sample_rate)
    output.writeframes(raw)
(root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/narration_timing_01.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
(root / 'project_01.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP33 음성과 자막·컷 동기화하는 단계 :: ', len(captions), duration, flush=True)

