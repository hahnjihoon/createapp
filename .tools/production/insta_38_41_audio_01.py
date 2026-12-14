import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--episode', type=int)
parser.add_argument('--revision', type=int)
options = parser.parse_args()
base = Path(__file__).resolve().parents[2]
python = base / '.tools/qwen3/Scripts/python.exe'
jobs = sorted((base / 'scp_document/shorts').glob('insta_scp_*_ep*/project_01.json'))
for project_path in jobs:
    project = json.loads(project_path.read_text(encoding='utf-8'))
    if project['episode'] not in (38, 39, 40, 41) or options.episode is not None and project['episode'] != options.episode:
        continue
    root = project_path.parent
    revision = options.revision or project.get('audio_revision', 1)
    cache = root / '.production' / f'audio_{revision:02d}'
    cache.mkdir(parents=True, exist_ok=True)
    reference = root / 'references/reference_01.wav'
    reference_text = root / 'references/reference_01.txt'
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == project['reference_sha256']
    output = root / 'exports' / f"INSTA_EP{project['episode']}_SCP{project['scp']}_narration_{revision:02d}.mp3"
    source = root / 'narration_script_01.txt'
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    result_path = cache / 'result_01.json'
    if output.exists() and result_path.exists():
        previous = json.loads(result_path.read_text(encoding='utf-8'))
        assert previous['source_sha256'] == source_hash
        print('인스타 기존 연속 음성을 보존하는 단계 :: ', project['episode'], output, flush=True)
        continue
    settings = project['synthesis_settings']
    command = [str(python), '-X', 'utf8', str(base / '.tools/production/qwen3_narrate_01.py'), '--text-file', str(source), '--output', str(output), '--reference-audio', str(reference), '--reference-text', str(reference_text), '--local-only', '--device', 'cuda', '--seed', str(settings['seed']), '--max-new-tokens', str(settings['max_new_tokens'])]
    request = {'episode': project['episode'], 'model': settings['model'], 'source_sha256': source_hash, 'reference_sha256': project['reference_sha256'], 'reference_origin': '.tools/qwen3_voices/narrator_20261214', 'same_approved_reference_for_all_four': True, 'whole_episode_script_one_call': True, 'post_synthesis_speed_change': False, 'opening_naturally_timed': True, 'command': command, 'direct_audio_listening': False}
    (cache / 'request_01.json').write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    environment = os.environ.copy()
    environment['PYTHONUTF8'] = '1'
    environment['PYTHONUNBUFFERED'] = '1'
    print('인스타 승인 음색으로 전체 원고를 합성하는 단계 :: ', project['episode'], project['scp'], flush=True)
    with (cache / 'tts_console_01.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, cwd=base, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        for line in process.stdout:
            log.write(line)
            log.flush()
            print(line, end='', flush=True)
        returncode = process.wait()
    if returncode:
        raise subprocess.CalledProcessError(returncode, command)
    run = base / '.tools/qwen3_runs' / output.stem
    metadata = json.loads((run / 'generation.json').read_text(encoding='utf-8'))
    assert metadata['model'] == 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'
    assert metadata['text'] == source.read_text(encoding='utf-8').strip()
    assert metadata['reference_audio'] == str(reference.resolve())
    assert metadata['post_synthesis_speed_change'] is False
    shutil.copy2(run / 'narration.wav', root / f'audio/narrator_continuous_{revision:02d}.wav')
    request['generation'] = metadata
    request['mp3'] = output.relative_to(base).as_posix()
    request['wave'] = (root / f'audio/narrator_continuous_{revision:02d}.wav').relative_to(base).as_posix()
    request['mp3_sha256'] = hashlib.sha256(output.read_bytes()).hexdigest()
    result_path.write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('인스타 전체 원고 연속 합성을 완료하는 단계 :: ', project['episode'], round(metadata['duration_seconds'], 2), flush=True)
