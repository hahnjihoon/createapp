import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_871_ep41'
source = root / 'narration_script_01.txt'
output = root / 'exports/EP41_SCP871_narration_trial_01.mp3'
work = root / '.production/voice_trial_01'
voice_description = 'A native Korean mature adult man with a naturally warm, settled low-mid register. An ordinary real person speaking comfortably to one adult listener, with clear Korean pronunciation, gently connected phrases and unobtrusive breaths. Quiet and matter-of-fact, friendly but restrained. A relaxed conversational rhythm, neither rushed nor dragged, with small natural variations in stress and pitch. Respect the written comma pauses and fully finish polite Korean sentence endings. Keep an unforced healthy speaking voice. No artificial age, rasp, gravel, growl, breathy whisper, booming bass, announcer cadence, trailer performance, theatrical narration or exaggerated suspense.'
text = source.read_text(encoding='utf-8').strip()
if not text:
    raise ValueError('낭독 원고가 비어 있습니다.')
if output.exists():
    raise FileExistsError(output)
for folder in (output.parent, root / 'audio', work):
    folder.mkdir(parents=True, exist_ok=True)
command = [
    str(base / '.tools/qwen3/Scripts/python.exe'), '-X', 'utf8',
    str(base / '.tools/production/qwen3_narrate_01.py'),
    '--text-file', str(source), '--output', str(output),
    '--local-only', '--device', 'cuda', '--seed', '40531',
    '--max-new-tokens', '2048', '--voice-description', voice_description,
]
request = {
    'episode': 41,
    'model': 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign',
    'method': 'one continuous synthesis of the entire narrator script',
    'voice_description_source': '.tools/production/ep40_529_rebuild_03.py: project voice_design',
    'voice_description': voice_description,
    'seed': 40531,
    'seed_source': 'documented EP40 Base seed reused for this new VoiceDesign trial; original VoiceDesign seed is unverified',
    'ep40_reference_files_available': False,
    'exact_ep40_voice_match_verified': False,
    'approval_status': 'unapproved recreated voice trial',
    'approved_reference_replaced': False,
    'source': source.relative_to(base).as_posix(),
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'command': command,
    'generation_overrides': {'max_new_tokens': 2048},
    'post_synthesis_speed_change': False,
    'direct_audio_listening': False,
}
(work / 'request_01.json').write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
environment = os.environ.copy()
environment['PYTHONUTF8'] = '1'
environment['PYTHONUNBUFFERED'] = '1'
started = time.perf_counter()
print('EP41 Qwen3 연속 나레이션 시안을 만드는 단계 :: ', request['model'], len(text), flush=True)
with (work / 'tts_console_01.log').open('w', encoding='utf-8') as log:
    process = subprocess.Popen(command, cwd=base, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    for line in process.stdout:
        log.write(line)
        log.flush()
        print(line, end='', flush=True)
    returncode = process.wait()
if returncode:
    raise subprocess.CalledProcessError(returncode, command)
generated = base / '.tools/qwen3_runs' / output.stem
metadata = json.loads((generated / 'generation.json').read_text(encoding='utf-8'))
if metadata['model'] != request['model'] or metadata['reference_audio'] is not None:
    raise RuntimeError('실행한 Qwen3 모델 기록이 시안 요청과 일치하지 않습니다.')
if metadata['text'] != text or metadata['post_synthesis_speed_change']:
    raise RuntimeError('연속 원고 또는 음성 속도 기록이 요청과 일치하지 않습니다.')
shutil.copy2(generated / 'narration.wav', root / 'audio/EP41_SCP871_narration_trial_01.wav')
request['generation'] = metadata
request['elapsed_seconds'] = time.perf_counter() - started
request['mp3_sha256'] = hashlib.sha256(output.read_bytes()).hexdigest()
(work / 'result_01.json').write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('EP41 Qwen3 연속 나레이션 시안을 저장하는 단계 :: ', output, round(metadata['duration_seconds'], 2), flush=True)
