import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6824'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ff = imageio_ffmpeg.get_ffmpeg_exe()
sr = 48000
rng = np.random.default_rng(56824)
with wave.open(str(root / 'references/ending_sound_01.wav'), 'rb') as old:
    ending = np.frombuffer(old.readframes(15 * sr), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
effects = []
for shot in p['shots']:
    name = shot['name']
    kind = None
    if name in ['moon_montana', 'transform_10_complete', 'nora_hears_howl', 'silver_emerges']:
        kind = 'howl'
    if name in ['transform_06_muzzle', 'wolf_strikes_frame', 'wolves_collision', 'wolf_breaches_workshop']:
        kind = 'roar'
    if any(word in name for word in ['shutter', 'impact', 'splinter', 'collision', 'breaks']):
        kind = 'impact'
    if name in ['bending_steel', 'annex_glass_falls', 'pine_tree_falls']:
        kind = 'debris'
    if name in ['transform_02_distress', 'transform_07_fur']:
        kind = 'breath'
    if name in ['ethan_reaches_nora', 'ethan_pulls_clear', 'nora_guides_ethan', 'handler_steps_out']:
        kind = 'footsteps'
    if kind:
        length = 3.8 if kind == 'howl' else 2.2 if kind in ['breath', 'footsteps'] else 1.5 if kind in ['roar', 'debris'] else .8
        z = np.arange(round(length * sr), dtype=np.float32) / sr
        if kind == 'howl':
            silver = 'silver' in name or 'second' in name
            f = (210 if silver else 165) + 105 * np.sin(np.pi * z / length) + 5 * np.sin(z * 27)
            phase = 2 * np.pi * np.cumsum(f) / sr
            env = np.sin(np.pi * z / length) ** 1.7
            fx = .022 * (np.sin(phase) + .28 * np.sin(phase * 2) + .10 * np.sin(phase * 3)) * env
        elif kind == 'roar':
            phase = 2 * np.pi * (68 * z + 5 * np.sin(z * 5))
            env = np.sin(np.pi * z / length) ** 1.2
            fx = (.015 * np.sin(phase) + .008 * np.sin(phase * 1.51) + .003 * rng.normal(size=len(z))) * env
        elif kind == 'breath':
            env = np.sin(np.pi * np.mod(z, 1.1) / 1.1) ** 2
            noise = np.convolve(rng.normal(size=len(z)), np.ones(20) / 20, mode='same')
            fx = (.013 * noise + .004 * np.sin(2 * np.pi * 79 * z)) * env
        elif kind == 'footsteps':
            age = np.mod(z, .53)
            fx = (.016 * np.sin(2 * np.pi * 84 * z) + .0025 * rng.normal(size=len(z))) * np.exp(-age * 62)
            fx *= np.minimum(1, (length - z) / .2)
        elif kind == 'debris':
            fx = (.008 * np.sin(2 * np.pi * 191 * z) + .004 * np.sin(2 * np.pi * 317 * z) + .009 * rng.normal(size=len(z))) * np.exp(-z * 4)
        else:
            fx = (.024 * np.sin(2 * np.pi * 47 * z) + .009 * np.sin(2 * np.pi * 271 * z) + .005 * rng.normal(size=len(z))) * np.exp(-z * 9)
        effects.append((round((shot['start'] + .12) * sr), fx.astype(np.float32), name, kind))
peak = 0
with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as spoken_file, wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(sr)
    for a in range(0, round(p['duration_seconds'] * sr), sr * 2):
        b = min(round(p['duration_seconds'] * sr), a + sr * 2)
        t = np.arange(a, b, dtype=np.float64) / sr
        spoken = np.frombuffer(spoken_file.readframes(b - a), dtype=np.int16).astype(np.float32) / 32768
        music = np.zeros(len(t), dtype=np.float32)
        for scene in p['scenes']:
            sid = scene['id']
            mask = (t >= (0 if sid == 1 else scene['start'])) & (t < scene['end'] + .12)
            if not np.any(mask):
                continue
            z = t[mask] - scene['start']
            ambience = rng.normal(0, .00065 if sid in [2, 5, 12] else .0011, len(z))
            local = np.zeros(len(z), dtype=np.float32)
            if sid in [1, 4, 12]:
                melody = np.array([220, 261.63, 293.66, 207.65, 246.94, 293.66, 311.13, 246.94])
                beat = 1.15 if sid == 12 else .88
                note, age = np.floor(z / beat).astype(int), np.mod(z, beat)
                freq = melody[(note + sid) % len(melody)]
                local += .005 * (np.sin(2 * np.pi * freq * age) + .25 * np.sin(4 * np.pi * freq * age)) * np.exp(-age * 5)
            if sid in [2, 3, 5]:
                age = np.mod(z, .82)
                local += .004 * np.sin(2 * np.pi * (164.81 if sid == 2 else 130.81) * z) * np.exp(-age * 10)
                local += .0015 * np.sin(2 * np.pi * 659.25 * z) * (np.sin(z * .35) ** 2)
            if sid in [6, 7, 8, 9]:
                beat = .68 if sid == 6 else .54 if sid == 7 else .42
                age = np.mod(z, beat)
                local += .011 * np.sin(2 * np.pi * 49 * z) * np.exp(-age * 26)
                local += .003 * np.sin(2 * np.pi * 73.416 * z) + .0015 * np.sin(2 * np.pi * 110 * z)
                if sid in [8, 9]:
                    freq = np.array([146.83, 164.81, 174.61, 130.81])[np.floor(z / 2.1).astype(int) % 4]
                    local += .002 * (np.sin(2 * np.pi * freq * z) + .35 * np.sin(4 * np.pi * freq * z)) * (np.sin(np.pi * age / beat) ** 2)
                if sid == 7:
                    local += .002 * rng.normal(size=len(z)) * np.exp(-np.mod(z, 3.1) * 70)
            if sid in [10, 11, 13]:
                local += (.002 if sid == 10 else .004) * np.sin(2 * np.pi * 36.708 * z)
                if sid == 11:
                    swell = np.sin(np.pi * np.mod(z, 9) / 9) ** 2
                    local += .0015 * (np.sin(2 * np.pi * 146.83 * z) + .45 * np.sin(2 * np.pi * 220 * z)) * swell
                if sid == 13:
                    local += .0012 * np.sin(2 * np.pi * 98 * z + 1.7 * np.sin(z * 3))
                    local += .0015 * np.sin(2 * np.pi * 52 * z) * np.exp(-np.mod(z, 1.2) * 30)
            fade = np.minimum(1, np.maximum(0, z) / .65) * np.minimum(1, np.maximum(0, scene['end'] + .12 - t[mask]) / .65)
            music[mask] = (local + ambience) * fade
        if float(np.sqrt(np.mean(spoken ** 2))) > .004:
            music *= .55
        stereo = np.column_stack([spoken + music, spoken + music * .94])
        for start, fx, name, kind in effects:
            ea, eb = max(a, start), min(b, start + len(fx))
            if eb > ea:
                stereo[ea - a:eb - a] += fx[ea - start:eb - start, None]
        black = next(x for x in p['special_segments'] if x['type'] == 'black_transition')
        stereo[(t >= black['start']) & (t < p['body_end'])] = 0
        final = t >= p['body_end']
        if np.any(final):
            ids = np.minimum(len(ending) - 1, np.maximum(0, np.arange(a, b)[final] - round(p['body_end'] * sr)))
            stereo[final] = ending[ids]
        peak = max(peak, float(np.max(np.abs(stereo))))
        output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_record_01.json').write_text(json.dumps({'peak': peak, 'scene_specific_original_score': True, 'effects': [{'start': start / sr, 'shot': name, 'kind': kind} for start, fx, name, kind in effects], 'dialogue': False, 'ending_source': 'common_01 / fixed original ending 15 seconds'}, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 5화 장면별 음악과 환경음 저장하는 단계 :: ', peak, len(effects), flush=True)
