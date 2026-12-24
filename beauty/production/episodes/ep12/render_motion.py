import json
import subprocess
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[4]
episode = base / 'beauty/shorts/ep12'
runner = Path(__file__).with_name('motion.py')
plan = json.loads((episode / 'script/motion_plan.json').read_text(encoding='utf-8'))
for item in [{'id': 'encode'}, *plan]:
    shot = item['id']
    cmd = [sys.executable, '-X', 'utf8', '-u', str(runner)]
    if shot == 'encode':
        if all((episode/'motion/prompt_cache'/(__import__('hashlib').sha256(it['prompt'].encode()).hexdigest()+'.pt')).exists() for it in plan):
            continue
        cmd.append('encode')
    else:
        if (episode / 'motion' / f"{shot}_seed{item['seed']}_{item['frames']}f.json").is_file():
            continue
        if not (episode / item['image']).is_file() or (len(sys.argv) > 1 and shot not in sys.argv[1:]):
            continue
        cmd.extend(['generate', '--shot', shot, '--frames', str(item['frames']), '--seed', str(item['seed'])])
        if len(sys.argv) > 1:
            cmd.append('--single')
    print("동작을 생성하는 단계 :: ", shot, flush=True)
    with (episode / 'work' / f'ltx_{shot}.log').open('w', encoding='utf-8') as log:
        subprocess.run(cmd, cwd=base, stdout=log, stderr=log, check=True)
