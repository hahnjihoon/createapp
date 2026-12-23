import json
import subprocess
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[4]
episode = base / 'scp_document/shorts/scp_409'
runner = Path(__file__).with_name('motion.py')
plan = json.loads((episode / 'script/motion_plan.json').read_text(encoding='utf-8'))
for item in [{'id': 'encode'}, *plan]:
    shot = item['id']
    cmd = [sys.executable, '-X', 'utf8', '-u', str(runner)]
    if shot == 'encode':
        if len(list((episode / 'motion/prompt_cache').glob('*.pt'))) == len(plan):
            continue
        cmd.append('encode')
    else:
        if (episode / 'motion' / f"{shot}_seed{item['seed']}_{item['frames']}f.json").is_file():
            continue
        cmd.extend(['generate', '--shot', shot, '--frames', str(item['frames']), '--seed', str(item['seed'])])
    print("동작을 생성하는 단계 :: ", shot, flush=True)
    with (episode / 'work' / f'ltx_{shot}.log').open('w', encoding='utf-8') as log:
        subprocess.run(cmd, cwd=base, stdout=log, stderr=log, check=True)
