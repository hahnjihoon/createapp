import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
import tinysoundfont

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_7589'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')
sr = 48000
rng = np.random.default_rng(67589)
synth = tinysoundfont.Synth(gain=-16, samplerate=sr)
sfid = synth.sfload(str(root / 'references/GeneralUser-GS.sf2'), max_voices=160)
programs = {0: 48, 1: 42, 2: 52, 3: 19, 4: 60, 5: 47, 6: 45, 7: 0, 8: 11}
for channel, preset in programs.items():
    synth.program_select(channel, sfid, 0, preset)
    synth.control_change(channel, 7, 85)
    synth.control_change(channel, 10, [44, 76, 64, 50, 82, 65, 40, 85, 50][channel])
events = []
chords = [(50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52), (50, 53, 57), (48, 52, 55), (46, 50, 53), (45, 49, 52)]
melody = [74, 72, 69, 65, 67, 69, 64, 61]
bar_start = 0.0
bar = 0
while bar_start < p['body_end']:
    scene = next((s for s in p['scenes'] if s['start'] <= bar_start < s['end'] + .11), p['scenes'][0])
    sid = scene['id']
    bpm = 84 if sid in [1, 3, 5, 8, 13] else 96 if sid in [2, 4, 6, 7, 9, 10, 11, 14] else 120
    if sid == 15:
        bpm = 116
    beat = 60 / bpm
    duration = beat * 4
    chord = chords[bar % len(chords)]
    strong = sid in [12, 15]
    for note in chord:
        events.extend([(bar_start, 1, 0, note + 12, 39 if strong else 27), (bar_start + duration * .95, 0, 0, note + 12, 0)])
    events.extend([(bar_start, 1, 1, chord[0] - 12, 43 if strong else 32), (bar_start + duration * .9, 0, 1, chord[0] - 12, 0)])
    if sid in [5, 8, 9, 11, 15] or bar % 4 == 0:
        for note in chord:
            events.extend([(bar_start + .08, 1, 2, note + 12, 36 if sid == 15 else 18), (bar_start + duration * .92, 0, 2, note + 12, 0)])
    if sid in [5, 8, 9, 11]:
        for note in [chord[0], chord[1] + 12]:
            events.extend([(bar_start, 1, 3, note, 24), (bar_start + duration * .88, 0, 3, note, 0)])
    if sid in [6, 7, 10, 12, 14, 15]:
        divisions = 8 if strong else 4
        for k in range(divisions):
            t = bar_start + k * duration / divisions
            note = chord[k % 3] + (12 if strong else 0)
            events.extend([(t, 1, 6, note, 37 if strong else 25), (t + beat * .34, 0, 6, note, 0)])
    if sid in [12, 15]:
        for k in [0, 2, 3]:
            t = bar_start + k * beat
            events.extend([(t, 1, 5, 38 if k == 0 else 45, 55 if k == 0 else 40), (t + beat * .6, 0, 5, 38 if k == 0 else 45, 0)])
        if bar % 2 == 0:
            for note in chord:
                events.extend([(bar_start, 1, 4, note + 12, 45), (bar_start + duration * .78, 0, 4, note + 12, 0)])
    if sid in [1, 2, 3, 13] and bar % 2 == 0:
        note = melody[(bar // 2) % len(melody)]
        events.extend([(bar_start + beat, 1, 7, note, 30), (bar_start + beat * 2.7, 0, 7, note, 0)])
    if sid in [4, 6, 9, 11] and bar % 2 == 1:
        note = melody[(bar // 2) % len(melody)] + 12
        events.extend([(bar_start + beat * 2, 1, 8, note, 25), (bar_start + beat * 3, 0, 8, note, 0)])
    bar_start += duration
    bar += 1
events = sorted((round(t * sr), kind, chan, note, vel) for t, kind, chan, note, vel in events if t < p['body_end'])
cursor = 0
peak = 0.0
with wave.open(str(root / 'audio/score_raw_01.wav'), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(sr)
    for frame, kind, channel, note, velocity in events:
        if frame > cursor:
            audio = np.frombuffer(synth.generate_simple(frame - cursor), dtype=np.float32)
            peak = max(peak, float(np.max(np.abs(audio))))
            output.writeframes((np.clip(audio, -.95, .95) * 32767).astype(np.int16).tobytes())
            cursor = frame
        if kind:
            synth.noteon(channel, note, velocity)
        else:
            synth.noteoff(channel, note)
    total = round(p['duration_seconds'] * sr)
    synth.notes_off()
    if total > cursor:
        audio = np.frombuffer(synth.generate_simple(total - cursor), dtype=np.float32)
        output.writeframes((np.clip(audio, -.95, .95) * 32767).astype(np.int16).tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/score_raw_01.wav'), '-af', 'aecho=0.8:0.55:75|143:0.12|0.07,loudnorm=I=-27:TP=-9:LRA=9', '-ar', str(sr), str(root / 'audio/score_01.wav')], check=True)
print('FIELD FILES 6화 연속 관현악과 합창 저장하는 단계 :: ', len(events), peak, flush=True)

effects = []
for shot in p['shots']:
    if shot['type'] != 'photo' or not shot['name'].endswith('_v01'):
        continue
    name = shot['source_name']
    kind = None
    if any(x in name for x in ['roar', 'white_wolf_revealed', 'forest_gold_eyes', 'caleb_black_wolf']):
        kind = 'roar'
    if any(x in name for x in ['wall_impact', 'glass_pressure', 'shields', 'breakout']):
        kind = 'impact'
    if any(x in name for x in ['pulse', 'crown_signal', 'submission']):
        kind = 'crown'
    if name == 'blue_defense':
        kind = 'defense'
    if any(x in name for x in ['departure', 'retreat', 'escape', 'arrival', 'corridor']):
        kind = 'steps'
    if name == 'village_response':
        kind = 'siren'
    if name == 'pulse_check':
        kind = 'medical_beep'
    if name in ['mortuary_hand', 'empty_mortuary']:
        kind = 'metal'
    if not kind:
        continue
    length = 4.0 if kind == 'siren' else .7 if kind == 'medical_beep' else 1.2 if kind == 'metal' else 2.6 if kind == 'roar' else 1.8 if kind in ['crown', 'defense', 'steps'] else .8
    z = np.arange(round(length * sr), dtype=np.float32) / sr
    if kind == 'siren':
        frequency = 680 + 180 * np.sin(2 * np.pi * .6 * z)
        phase = 2 * np.pi * np.cumsum(frequency) / sr
        envelope = np.minimum(1, z / .25) * np.minimum(1, (length - z) / .7)
        fx = (.012 * np.sin(phase) + .003 * np.sin(phase * 2)) * envelope
    elif kind == 'medical_beep':
        fx = .0045 * np.sin(2 * np.pi * 1050 * z) * np.sin(np.pi * z / length) ** 2
    elif kind == 'metal':
        fx = (.004 * np.sin(2 * np.pi * 345 * z) + .003 * np.sin(2 * np.pi * 587 * z) + .004 * rng.normal(size=len(z))) * np.exp(-z * 4.5)
    elif kind == 'roar':
        phase = 2 * np.pi * (63 * z + 6 * np.sin(z * 4.2))
        env = np.sin(np.pi * z / length) ** 1.2
        noise = np.convolve(rng.normal(size=len(z)), np.ones(9) / 9, mode='same')
        fx = (.016 * np.sin(phase) + .006 * np.sin(phase * 1.49) + .005 * noise) * env
    elif kind == 'impact':
        fx = (.026 * np.sin(2 * np.pi * 46 * z) + .008 * np.sin(2 * np.pi * 223 * z) + .008 * rng.normal(size=len(z))) * np.exp(-z * 10)
    elif kind == 'crown':
        fx = .009 * (np.sin(2 * np.pi * 87.31 * z) + .5 * np.sin(2 * np.pi * 174.61 * z)) * np.sin(np.pi * z / length) ** 2
    elif kind == 'defense':
        fx = .011 * (np.sin(2 * np.pi * (190 * z + 85 * z * z)) + .25 * rng.normal(size=len(z))) * np.sin(np.pi * z / length) ** 2
    else:
        age = np.mod(z, .47)
        fx = (.014 * np.sin(2 * np.pi * 88 * z) + .003 * rng.normal(size=len(z))) * np.exp(-age * 67) * np.minimum(1, (length - z) / .2)
    effects.append((round((shot['start'] + .08) * sr), fx.astype(np.float32), name, kind))
with wave.open(str(root / 'references/ending_sound_01.wav'), 'rb') as source:
    ending = np.frombuffer(source.readframes(source.getnframes()), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
dialogue = next(c for c in captions if c['speaker'] == 'DRACULA')
peak = 0.0
with wave.open(str(root / 'audio/narration_01.wav'), 'rb') as spoken_file, wave.open(str(root / 'audio/score_01.wav'), 'rb') as score_file, wave.open(str(root / 'audio/mix_01.wav'), 'wb') as output:
    output.setnchannels(2)
    output.setsampwidth(2)
    output.setframerate(sr)
    for a in range(0, round(p['duration_seconds'] * sr), 2 * sr):
        b = min(round(p['duration_seconds'] * sr), a + 2 * sr)
        t = np.arange(a, b, dtype=np.float64) / sr
        spoken = np.frombuffer(spoken_file.readframes(b - a), dtype=np.int16).astype(np.float32) / 32768
        music = np.frombuffer(score_file.readframes(b - a), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
        narration_active = float(np.sqrt(np.mean(spoken ** 2))) > .004
        music *= .42 if narration_active else .75
        music[(t >= dialogue['start'] - .5) & (t <= dialogue['end'] + .6)] *= .22
        ambience = rng.normal(0, .0007, len(t)).astype(np.float32)
        for s in p['scenes']:
            sid = s['id']
            mask = (t >= s['start']) & (t < s['end'] + .11)
            z = t[mask]
            if sid in [1, 2, 4]:
                ambience[mask] += rng.normal(0, .0015, len(z))
            if sid in [7, 10, 13, 14, 15]:
                ambience[mask] += .0015 * np.sin(2 * np.pi * 43 * z + .5 * np.sin(z * .8)) + rng.normal(0, .0009, len(z))
            if sid in [5, 8, 9]:
                ambience[mask] += .0007 * np.sin(2 * np.pi * 131 * z)
        stereo = np.column_stack([spoken + ambience, spoken + ambience * .94]) + music
        for start, fx, name, kind in effects:
            ea, eb = max(a, start), min(b, start + len(fx))
            if eb > ea:
                stereo[ea - a:eb - a] += fx[ea - start:eb - start, None]
        final = t >= p['body_end']
        if np.any(final):
            ids = np.minimum(len(ending) - 1, np.maximum(0, np.arange(a, b)[final] - round(p['body_end'] * sr)))
            stereo[final] = ending[ids]
        peak = max(peak, float(np.max(np.abs(stereo))))
        output.writeframes((np.clip(stereo, -.98, .98) * 32767).astype(np.int16).tobytes())
subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/mix_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_record_01.json').write_text(json.dumps({'score': 'original composition, continuous strings/cello/choir/organ/horns/timpani/pizzicato/piano/vibraphone', 'soundfont': 'GeneralUser GS 2.0.3 / S. Christian Collins', 'score_events': len(events), 'scene_music_resets': False, 'dialogue_ducking': True, 'peak': peak, 'effects': [{'start': s / sr, 'shot': n, 'kind': k} for s, fx, n, k in effects], 'fixed_ending_seconds': 15}, ensure_ascii=False, indent=2), encoding='utf-8')
print('FIELD FILES 6화 음성 음악 환경음 결합하는 단계 :: ', peak, len(effects), flush=True)
