import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[2] / 'scp_document/scp_18901'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
captions = json.loads((root / p['active_captions']).read_text(encoding='utf-8'))
rate = 48000
duration = p['duration_seconds']
count = round(duration * rate)
rng = np.random.default_rng(2018901)
bed = np.zeros(count, dtype=np.float32)
for scene in p['scenes']:
    a, b = round(scene['start'] * rate), round(scene['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    length = len(t) / rate
    note = [46.25, 43.65, 41.2, 36.71, 38.89, 41.2][scene['id'] - 1]
    envelope = np.minimum(1, t / .3) * np.minimum(1, (length - t) / .35)
    score = np.sin(2 * np.pi * note * t) * .0040
    for ratio, volume in [(1.4983, .0018), (2.003, .0015), (2.8284, .0007)]:
        score += np.sin(2 * np.pi * note * ratio * t + .09 * np.sin(2 * np.pi * .16 * t)) * volume
    score *= .8 + .18 * np.sin(2 * np.pi * .13 * t) ** 2
    bed[a:b] += score * envelope
for shot in p['shots']:
    a, b = round(shot['start'] * rate), round(shot['end'] * rate)
    t = np.arange(b - a, dtype=np.float32) / rate
    name = shot['name']
    if name in ['approach', 'cctv', 'comparison', 'experiment', 'containment', 'robot', 'global']:
        bed[a:b] += np.sin(2 * np.pi * 60 * t) * .0008 + np.sin(2 * np.pi * 120 * t) * .0004
    if name in ['hypnosis', 'tunnel', 'living_tunnel']:
        noise = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(19) / 19, mode='same')
        engine = np.sin(2 * np.pi * (53 * t + .07 * np.sin(2 * np.pi * .5 * t))) * .0018
        engine += np.sin(2 * np.pi * 106.3 * t) * .0006
        bed[a:b] += noise * .0019 + engine
    if name in ['living_tunnel', 'cavern', 'dissolve', 'trapped', 'absorption', 'network']:
        phase = t % (1.05 if name in ['trapped', 'absorption'] else 1.45)
        heartbeat = np.sin(2 * np.pi * 46 * phase) * np.exp(-phase * 19)
        heartbeat += np.sin(2 * np.pi * 39 * np.maximum(0, phase - .16)) * np.exp(-np.maximum(0, phase - .16) * 22) * (phase > .16) * .6
        liquid = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(71) / 71, mode='same')
        bed[a:b] += heartbeat * .0023 + liquid * .0035 * (.4 + .6 * np.sin(2 * np.pi * .31 * t) ** 2)
    if name in ['airfield', 'last_car']:
        wind = np.convolve(rng.standard_normal(len(t)).astype(np.float32), np.ones(27) / 27, mode='same')
        bed[a:b] += wind * .002
    if name == 'approach':
        for stamp in [.2, .75, 1.3]:
            x = np.arange(round(.18 * rate), dtype=np.float32) / rate
            step = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 45) * .002
            cursor = a + round(stamp * rate)
            bed[cursor:cursor+len(step)] += step
    if name in ['approach', 'last_car']:
        stamp = 1.55 if name == 'approach' else min(2.8, (b-a)/rate-2)
        for shift in [0, .17]:
            x = np.arange(round(.08 * rate), dtype=np.float32) / rate
            beep = np.sin(2 * np.pi * 1820 * x) * np.sin(np.pi * x / .08) ** 2 * .005
            cursor = a + round((stamp + shift) * rate)
            bed[cursor:cursor+len(beep)] += beep
    if name in ['cctv', 'network', 'robot']:
        stamp = shot.get('change_at', (b-a)/rate-.65)
        cursor = a + round(stamp * rate)
        mute_end = min(b, cursor + round(.36 * rate))
        bed[cursor:mute_end] *= .04
        if name != 'cctv':
            x = np.arange(round(.09 * rate), dtype=np.float32) / rate
            burst = np.sin(2 * np.pi * 1270 * x) * np.exp(-x * 32) * .004
            bed[cursor:cursor+len(x)] += burst
last = p['shots'][-1]
a = round(last['start'] * rate)
bed[a:] *= .33
timeline = np.arange(count, dtype=np.float32) / rate
fade = np.minimum(1, timeline / .2) * np.minimum(1, np.maximum(0, duration - 2.4 - timeline) / .18)
bed *= fade
stereo = np.column_stack([bed, bed + np.roll(bed, 263) * .07])
sound = root / 'audio/sound_design_01.wav'
with wave.open(str(sound), 'wb') as output:
    output.setnchannels(2); output.setsampwidth(2); output.setframerate(rate)
    output.writeframes((np.clip(stereo, -.95, .95) * 32767).astype(np.int16).tobytes())
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6200,loudnorm=I=-29:TP=-8:LRA=9[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.5:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(sound), '-filter_complex', graph, '-map', '[a]', '-t', str(duration), '-ar', str(rate), '-ac', '2', str(root / p['active_mix'])], check=True)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_mix']), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_01.mp3')], check=True)
(root / '.production/sound_design_01.json').write_text(json.dumps({'original_synthesis': True, 'effects': ['형광등 전기음', '발걸음', '차량 잠금 해제음', '타이어와 엔진 저음', '생체 박동과 점성 액체', '신호 단절음'], 'direct_dialogue': False, 'entity_voice': False, 'screams': False, 'duck_music_under_speech': True}, ensure_ascii=False, indent=2), encoding='utf-8')
print('EP20 차량·터널·소화기관 음향 저장하는 단계 :: ', duration, flush=True)
