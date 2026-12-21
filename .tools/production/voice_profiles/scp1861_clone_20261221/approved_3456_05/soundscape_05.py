import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[2]
CACHE = ROOT / '.production/revision_05'
FFMPEG = BASE / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe'
timeline = json.loads((CACHE / 'timeline_05.json').read_text(encoding='utf-8'))
rate = 24000
count = round(timeline['duration'] * rate)
music = np.zeros((count, 2), dtype=np.float32)
effects = np.zeros_like(music)
tracks = {}
music_folder = ROOT / 'audio/music_05'
music_folder.mkdir(exist_ok=True)
source_folder = ROOT.parent / 'scp_3008_20261215/audio/music_24'
for title in ['Long Note Two', 'Ossuary 6 - Air', 'Ossuary 7 - Resolve']:
    source = music_folder / (title + '.wav')
    if not source.exists():
        shutil.copy2(source_folder / source.name, source)
    decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(source), '-f', 'f32le', '-ar', str(rate), '-ac', '2', 'pipe:1'], capture_output=True, check=True)
    tracks[title] = np.frombuffer(decoded.stdout, dtype='<f4').reshape(-1, 2)
shutil.copy2(source_folder / 'music_sources_24.json', music_folder / 'music_sources_05.json')
plans = {
    1: ('Ossuary 6 - Air', 10, -28, '산사태 현장과 비정상적 흔적'),
    2: ('Long Note Two', 30, -29, '계곡과 구조 경로 확인'),
    3: ('Long Note Two', 80, -28, '세 갈래 발자국 추적'),
    4: ('Long Note Two', 135, -29, '과거 목격 기록'),
    5: ('Ossuary 6 - Air', 45, -27, '모이라의 목격과 추적'),
    6: ('Long Note Two', 185, -28.5, '서쪽으로 진입'),
    7: ('Ossuary 6 - Air', 90, -27, '채석장 위의 위협'),
    8: ('Ossuary 6 - Air', 130, -27, '터널 밖 발굽 소리'),
    9: ('Ossuary 7 - Resolve', 20, -28.5, '생존자 발견'),
    10: ('Long Note Two', 240, -28.5, '대피 통로 확보'),
    11: ('Ossuary 6 - Air', 165, -26, '터널 위의 추격'),
    12: ('Ossuary 6 - Air', 205, -26, '막힌 출구와 우회'),
    13: ('Ossuary 6 - Air', 245, -27, '발전소 외벽의 위협'),
    14: ('Long Note Two', 290, -28, '담수 경계 발견'),
    15: ('Ossuary 7 - Resolve', 75, -28, '강을 건널 준비'),
    16: ('Ossuary 7 - Resolve', 110, -27, '부상자의 느린 이동'),
    17: ('Ossuary 6 - Air', 290, -25.5, '두 번째 개체의 접근'),
    18: ('Ossuary 6 - Air', 330, -26, '모이라와 마지막 대피'),
    19: ('Ossuary 7 - Resolve', 150, -27, '담수 강을 건너 구조'),
    20: ('Long Note Two', 345, -28, '구조 뒤 남은 위협'),
    21: ('Long Note Two', 390, -28, '격리되지 않은 존재'),
}
cues = []
for index, scene in enumerate(timeline['scenes']):
    title, source_in, target_db, reason = plans[scene['scene']]
    first = max(0, round((scene['start'] - .65) * rate))
    end = timeline['duration'] if index == len(timeline['scenes']) - 1 else scene['end'] + .65
    last = min(count, round(end * rate))
    length = last - first
    source = tracks[title]
    source_first = min(round(source_in * rate), max(0, len(source) - length - rate))
    clip = source[source_first:source_first + length].copy()
    assert len(clip) == length
    rms = float(np.sqrt(np.mean(clip.astype(np.float64) ** 2)))
    gain = 10 ** (target_db / 20) / max(rms, 1e-8)
    clip *= gain
    envelope = np.ones(length, dtype=np.float32)
    fade = min(round(1.3 * rate), length // 3)
    envelope[:fade] = np.linspace(0, 1, fade)
    envelope[-fade:] = np.linspace(1, 0, fade)
    music[first:last] += clip * envelope[:, None]
    cues.append({'scene': scene['scene'], 'start': first / rate, 'end': last / rate, 'title': title, 'source_in': source_first / rate, 'gain': gain, 'reason': reason, 'fades_apply_to_music_only': True})
voice_decoded = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', timeline['voice'], '-f', 'f32le', '-ar', str(rate), '-ac', '2', 'pipe:1'], capture_output=True, check=True)
voice = np.frombuffer(voice_decoded.stdout, dtype='<f4').reshape(-1, 2)
placed = np.zeros((count, 2), dtype=np.float32)
first = round(timeline['audio_delay'] * rate)
assert first >= 0 and first + len(voice) < timeline['body_frames'] / 30 * rate
placed[first:first + len(voice)] = voice
block = 480
mono = placed.mean(axis=1)
padded = np.pad(mono, (0, (-len(mono)) % block))
active = (np.sqrt(np.mean(padded.reshape(-1, block) ** 2, axis=1)) > 10 ** (-38 / 20)).astype(np.float32)
active = np.convolve(active, np.ones(15) / 15, mode='same')
for first in range(0, count, rate):
    last = min(count, first + rate)
    envelope = np.interp(np.arange(first, last) / block, np.arange(len(active)), active)
    music[first:last] *= (1 - .2057 * envelope)[:, None]
rng = np.random.default_rng(345605)
events = []
for scene in timeline['scenes']:
    if scene['scene'] in [5, 7, 8, 11, 13, 17, 18]:
        at = scene['start'] + (scene['end'] - scene['start']) * .65
        for hit in range(2):
            n = round(.6 * rate)
            t = np.arange(n) / rate
            signal = (.038 * np.sin(2 * np.pi * 54 * t) + .016 * np.sin(2 * np.pi * 121 * t) + rng.normal(0, .008, n)) * np.exp(-t * 13) * np.minimum(t / .008, 1)
            start = round(at * rate)
            if start + n < count:
                effects[start:start + n, 0] += signal
                effects[start:start + n, 1] += signal * .85
                events.append({'scene': scene['scene'], 'start': at, 'type': 'distant_single_hoof', 'original_synthesis': True, 'looped': False})
            at += float(rng.uniform(.8, 1.4))
music[-2 * rate:] *= np.linspace(1, 0, 2 * rate)[:, None]
music_path = CACHE / 'music_bed_05.wav'
if not music_path.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '2', '-i', 'pipe:0', '-c:a', 'pcm_s24le', str(music_path)], input=music.astype('<f4').tobytes(), check=True)
analysis = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(music_path), '-af', 'loudnorm=I=-28:TP=-5:LRA=12:print_format=json', '-f', 'null', 'NUL'], capture_output=True, text=True, encoding='utf-8', check=True)
level = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}') + 1])
music_gain = -28 - float(level['input_i'])
mix = placed + music * 10 ** (music_gain / 20) + effects
premix = CACHE / 'premix_05.wav'
if not premix.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '2', '-i', 'pipe:0', '-c:a', 'pcm_s24le', str(premix)], input=mix.astype('<f4').tobytes(), check=True)
final_mix = CACHE / 'final_mix_05.wav'
if not final_mix.exists():
    subprocess.run([str(FFMPEG), '-nostdin', '-n', '-v', 'error', '-i', str(premix), '-af', 'alimiter=limit=0.79:level=false:latency=true', '-ar', str(rate), '-ac', '2', '-c:a', 'pcm_s24le', str(final_mix)], check=True)
report = {'music_sources': 'audio/music_05/music_sources_05.json', 'music_cues': cues, 'effects': events, 'music_target_lufs': -28, 'music_master_gain_db': music_gain, 'narration_target_lufs': -17, 'narration_tempo_factor': 1.0, 'narration_crossfade': False, 'narration_fade_out': False, 'voice_source_samples_placed': len(voice), 'voice_source_samples_removed': 0, 'whole_voice_end_on_timeline': (round(timeline['audio_delay'] * rate) + len(voice)) / rate, 'body_end_on_timeline': timeline['body_frames'] / 30, 'direct_audio_listening': False}
(CACHE / 'soundscape_05.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
original_text = (ROOT / 'exports/upload_text_01.txt').read_text(encoding='utf-8')
if not (CACHE / 'previous_upload_text_01.txt').exists():
    (CACHE / 'previous_upload_text_01.txt').write_text(original_text, encoding='utf-8')
credit = '\n음악: Kevin MacLeod (incompetech.com)\nLong Note Two — https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100420\nOssuary 6 - Air — https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1500048\nOssuary 7 - Resolve — https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1500049\nCC BY 4.0 — https://creativecommons.org/licenses/by/4.0/\n음악은 장면에 맞게 발췌하고 음량 및 연결을 편집했습니다.\n'
new_text = original_text if 'Kevin MacLeod' in original_text else original_text.rstrip() + '\n' + credit
if 'fragment:foundation-icons-license-box' not in new_text:
    new_text += '\nSCP 재단 로고: far2 및 Aelanna / CC BY-SA 3.0\nhttps://scp-wiki.wikidot.com/fragment:foundation-icons-license-box\n'
(ROOT / 'exports/upload_text_02.txt').write_text(new_text, encoding='utf-8')
print('나레이션 전체를 보존하고 장면별 음악만 전환하는 단계 :: ', len(cues), len(events), timeline['duration'], flush=True)
