import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_6717'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
rng = np.random.default_rng(46717)
with wave.open(str(root / 'references/ending_sound_01.wav'), 'rb') as old:
    ending = np.frombuffer(old.readframes(15 * sr), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
raw = subprocess.run([ff, '-v', 'error', '-i', str(root / '.production/anomaly_source_01.mp3'), '-f', 's16le', '-ar', str(sr), '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
phrase = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
live = np.flatnonzero(np.abs(phrase) > .0025)
phrase = phrase[max(0, live[0] - round(.04 * sr)):min(len(phrase), live[-1] + round(.06 * sr))]
phrase *= min(2.5, .08 / max(.001, float(np.sqrt(np.mean(phrase ** 2)))))
if len(phrase) > round(3.2 * sr):
    raise RuntimeError('지정 변칙 음성 구간보다 긴 응답')
effects = []
for shot in p['shots']:
    if shot['name'] in ['central_gray_intro', 'all_heads_turn', 'gray_wall_breach', 'egg_full_scale', 'town_moves_tower', 'exit_observation']:
        t = np.arange(round(.8 * sr), dtype=np.float32) / sr
        fx = (.022 * np.sin(2 * np.pi * 38 * t) + .003 * rng.normal(size=len(t))) * np.exp(-t * 7)
        effects.append((round(shot['start'] * sr), fx))
    if shot['name'] == 'archive_roof_escape':
        t = np.arange(round(shot['end'] - shot['start']) * sr, dtype=np.float32) / sr
        fx = .007 * np.sin(2 * np.pi * 57 * t) * (.6 + .4 * np.sin(2 * np.pi * 15 * t))
        effects.append((round(shot['start'] * sr), fx))
anomalies = []
for segment in p['special_segments']:
    if segment['type'] != 'anomaly':
        continue
    room = segment['end'] - segment['start'] - len(phrase) / sr - .08
    offsets = [0, max(.1, room)] if segment['scene'] == 5 else list(np.linspace(0, max(0, room), 4))
    for index, offset in enumerate(offsets):
        audio = phrase.copy()
        if segment['scene'] == 12:
            speed = [1, .987, 1.014, .996][index]
            audio = np.interp(np.arange(0, len(phrase), speed), np.arange(len(phrase)), phrase).astype(np.float32) * .52
        start = round((segment['start'] + offset) * sr)
        cap = max(0, round(segment['end'] * sr) - start)
        audio = audio[:cap]
        if len(audio) > round(.1 * sr):
            audio[-round(.08 * sr):] *= np.linspace(1, 0, round(.08 * sr))
        anomalies.append((start, audio, index))
peak = 0
with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as spoken_file, wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(sr)
    for a in range(0, round(p['duration_seconds'] * sr), sr * 2):
        b = min(round(p['duration_seconds'] * sr), a + sr * 2)
        t = np.arange(a, b, dtype=np.float32) / sr
        spoken = np.frombuffer(spoken_file.readframes(b - a), dtype=np.int16).astype(np.float32) / 32768
        music = np.zeros(len(t), dtype=np.float32)
        for scene in p['scenes']:
            sid = scene['id']
            mask = (t >= (0 if sid == 1 else scene['start'])) & (t < scene['end'] + .12)
            if not np.any(mask):
                continue
            z = t[mask] - scene['start']
            ambience = rng.normal(0, .0007 if sid in [2, 13] else .0011, len(z)).astype(np.float32)
            local = np.zeros(len(z), dtype=np.float32)
            if sid in [1, 2, 3, 4, 6, 9]:
                melody = np.array([261.63, 329.63, 392, 329.63, 293.66, 349.23, 440, 349.23], dtype=np.float32)
                if sid in [4, 6, 9]:
                    melody = np.array([220, 261.63, 293.66, 207.65, 246.94, 293.66, 311.13, 246.94], dtype=np.float32)
                beat = .6 if sid == 1 else .72 if sid == 6 else .66
                note = np.floor(z / beat).astype(int)
                age = np.mod(z, beat)
                freq = melody[(note + sid) % len(melody)]
                piano = (np.sin(2 * np.pi * freq * age) + .32 * np.sin(2 * np.pi * freq * 2 * age) + .12 * np.sin(2 * np.pi * freq * 3 * age)) * np.exp(-age * 6)
                local += (.006 if sid == 1 else .0035) * piano
                local += .0022 * np.sin(2 * np.pi * 65.406 * age) * np.exp(-age * 10)
                if sid != 1:
                    local += .0007 * np.sin(2 * np.pi * freq * 1.006 * age) * np.exp(-age * 4)
                if sid in [3, 4, 6]:
                    tick = np.mod(z, 1)
                    local += .002 * np.sin(2 * np.pi * 1100 * z) * np.exp(-tick * 180)
                if sid == 3:
                    ambience *= 1.7
            else:
                chord = np.floor(z / 10).astype(int) % 4
                freq = np.array([36.708, 34.648, 32.703, 38.891], dtype=np.float32)[chord]
                phase = 2 * np.pi * freq * z
                local += .004 * np.sin(phase) + .002 * np.sin(phase * 1.5)
                if sid in [5, 12]:
                    beat = np.mod(z, .45 if sid == 12 else .57)
                    local += .012 * np.sin(2 * np.pi * 52 * z) * np.exp(-beat * 30)
                    local += .0018 * np.sin(phase * 8) * np.exp(-beat * 5)
                    ambience += rng.normal(0, .0012, len(z)).astype(np.float32) * np.exp(-beat * 65)
                if sid == 10:
                    swell = np.sin(np.pi * np.mod(z, 8) / 8) ** 2
                    local += .0018 * (np.sin(phase * 6) + .55 * np.sin(phase * 9) + .25 * np.sin(phase * 12)) * swell
                if sid in [7, 11]:
                    beat = np.mod(z, 1.15 if sid == 7 else .8)
                    local += .009 * np.sin(2 * np.pi * 43 * z) * np.exp(-beat * 20)
                    local += .001 * np.sin(2 * np.pi * 97 * z + .15 * np.sin(z * .6))
                if sid == 8:
                    local += .0015 * np.sin(2 * np.pi * 146.83 * z) * np.sin(np.pi * np.mod(z, 3) / 3) ** 2
            if sid == 13:
                local *= 0
                ambience *= .65
            fade = np.minimum(1, np.maximum(0, z) / .7) * np.minimum(1, np.maximum(0, scene['end'] + .12 - t[mask]) / .7)
            music[mask] = (local + ambience) * fade
        if float(np.sqrt(np.mean(spoken ** 2))) > .004:
            music *= .55
        for segment in p['special_segments']:
            if segment['type'] == 'anomaly':
                music[(t >= segment['start']) & (t < segment['end'])] *= .35
        stereo = np.column_stack([spoken + music, spoken + music * .94])
        for start, fx in effects:
            ea, eb = max(a, start), min(b, start + len(fx))
            if eb > ea:
                stereo[ea - a:eb - a] += fx[ea - start:eb - start, None]
        for start, audio, index in anomalies:
            ea, eb = max(a, start), min(b, start + len(audio))
            if eb > ea:
                stereo[ea - a:eb - a, index % 2] += audio[ea - start:eb - start]
                stereo[ea - a:eb - a, (index + 1) % 2] += audio[ea - start:eb - start] * .85
        city = next(x for x in p['special_segments'] if x['type'] == 'final_city')
        report = next(x for x in p['special_segments'] if x['type'] == 'final_report')
        tail = (t >= city['start']) & (t < p['body_end'])
        stereo[tail] = rng.normal(0, .00055, (np.count_nonzero(tail), 2))
        black = (t >= city['end']) & (t < report['start'])
        stereo[black] = 0
        final = t >= p['body_end']
        if np.any(final):
            ids = np.minimum(len(ending) - 1, np.maximum(0, np.arange(a, b)[final] - round(p['body_end'] * sr)))
            stereo[final] = ending[ids]
        peak = max(peak, float(np.max(np.abs(stereo))))
        output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_record_01.json').write_text(json.dumps({'peak': peak, 'scene_specific_original_score': True, 'anomaly_phrase': "I don't recognize you.", 'anomaly_voice': 'en-US-ChristopherNeural / +0% / -12Hz', 'anomaly_scenes': [5, 12], 'anomaly_source_duration_seconds': len(phrase) / sr, 'ending_source': 'EP03 last 15 seconds', 'music_removed_for_final_twist': True}, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 4화 장면별 음악과 지정 변칙 음성 저장하는 단계 :: ', peak, len(phrase) / sr, flush=True)
