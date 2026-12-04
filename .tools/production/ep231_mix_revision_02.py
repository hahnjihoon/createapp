import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_231'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
mix = root / 'audio/mix_02.wav'
graph = '[0:a]asplit[voice][control];[1:a]highpass=f=27,lowpass=f=6500,loudnorm=I=-29:TP=-8:LRA=8[sound];[sound][control]sidechaincompress=threshold=0.055:ratio=2.3:attack=8:release=120[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:level=disabled[a]'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(root / p['active_narration']), '-i', str(root / 'audio/sound_design_01.wav'), '-filter_complex', graph, '-map', '[a]', '-t', str(p['duration_seconds']), '-ar', '48000', '-ac', '2', str(mix)], check=True)
old_audio = root / 'exports/audio_mix_01.mp3'
old_saved = root / '.production/audio_mix_draft_01.mp3'
if old_audio.exists() and not old_saved.exists():
    old_audio.rename(old_saved)
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(mix), '-c:a', 'libmp3lame', '-b:a', '192k', str(root / 'exports/audio_mix_02.mp3')], check=True)
previous = root / p['encoding']['actual']['candidate']
candidate = root / '.production/final_candidate_03.mp4'
subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(previous), '-i', str(mix), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-t', str(p['duration_seconds']), '-movflags', '+faststart', str(candidate)], check=True)
if candidate.stat().st_size > 50000000:
    raise RuntimeError('최대 50MB 초과: ' + str(candidate.stat().st_size))
p['active_mix'] = 'audio/mix_02.wav'
p['encoding']['actual']['candidate'] = '.production/final_candidate_03.mp4'
p['encoding']['actual']['file_bytes'] = candidate.stat().st_size
p['encoding']['actual']['file_MB'] = round(candidate.stat().st_size / 1000000, 3)
p['audio_policy']['music_loudness_before_ducking_lufs'] = -29
p['audio_policy']['revision_note'] = '나레이션을 가리지 않는 범위에서 음악·초침의 가청성을 보완.'
(root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
(root / '.production/encoding_03.json').write_text(json.dumps(p['encoding']['actual'], ensure_ascii=False, indent=2), encoding='utf-8')
publish = (base / '.tools/production/ep231_publish_01.py').read_text(encoding='utf-8').replace('audio_mix_01.mp3', 'audio_mix_02.mp3')
(base / '.tools/production/ep231_publish_02.py').write_text(publish, encoding='utf-8')
print('EP15 배경음 균형 보완하는 단계 :: ', candidate, p['encoding']['actual']['file_MB'], flush=True)
