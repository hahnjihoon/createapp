import json
import shutil
import subprocess
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_939_ep38'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
python = base / '.tools/qwen3/Scripts/python.exe'
cli = base / '.tools/production/qwen3_narrate_01.py'
for index, (role, voice) in enumerate(p['voices'].items()):
    output = root / voice['continuous_audio']
    if not output.exists():
        print('화자 전체 원고를 연속 합성하는 단계 :: ', role, flush=True)
        subprocess.run([
            str(python), '-X', 'utf8', str(cli), '--text-file', str(root / voice['continuous_text']),
            '--output', str(output), '--reference-audio', str(root / voice['reference']),
            '--reference-text', str((root / voice['reference']).with_suffix('.txt')),
            '--local-only', '--seed', str(93900 + index),
        ], check=True, cwd=base)
    work = base / '.tools/qwen3_runs' / output.stem
    shutil.copy2(work / 'narration.wav', output.with_suffix('.wav'))
    shutil.copy2(work / 'generation.json', output.with_suffix('.json'))
    record = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
    assert record['text'] == (root / voice['continuous_text']).read_text(encoding='utf-8').strip()
    assert record['post_synthesis_speed_change'] is False
    print('화자 연속 원본을 보관하는 단계 :: ', role, record['duration_seconds'], flush=True)
