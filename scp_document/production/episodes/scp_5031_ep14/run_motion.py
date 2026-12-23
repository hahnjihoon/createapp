import argparse
import json
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--seed', type=int, default=503114)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
order = ['scene_06_01', 'scene_09_01', 'scene_04_05', 'scene_05_03', 'scene_07_03',
         'scene_09_04', 'scene_03_05', 'scene_04_01', 'scene_04_02', 'scene_06_04',
         'scene_07_04', 'scene_08_02', 'scene_08_03', 'scene_09_02', 'scene_09_03',
         'scene_02_05', 'scene_05_02', 'scene_05_04', 'scene_06_02',
         'scene_10_02', 'scene_10_03', 'scene_11_02', 'scene_11_03',
         'scene_12_01', 'scene_12_04', 'scene_13_03', 'scene_13_04', 'scene_14_05']
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
for shot in order:
    image = next(row for row in manifest if row['id'] == shot)
    if image['status'] != 'reviewed' or not (EPISODE / image['file']).is_file():
        continue
    destination = EPISODE / 'motion' / f'{shot}_seed{options.seed}_161f.json'
    if destination.is_file():
        continue
    print('동작 영상을 한 컷씩 생성하는 단계 :: ', shot, flush=True)
    command = [sys.executable, str(Path(__file__).with_name('motion.py')), 'generate', '--shot', shot,
               '--frames', '161', '--width', '960', '--height', '544', '--seed', str(options.seed)]
    if shot == 'scene_12_04':
        command += ['--start-image', str(EPISODE / 'images/scene_12_01.png'),
                    '--end-image', str(EPISODE / 'images/scene_12_04.png')]
    with (EPISODE / 'work' / f'{shot}_motion_{options.seed}.log').open('w', encoding='utf-8') as log:
        process = subprocess.run(command, cwd=BASE, stdout=log, stderr=log)
    if process.returncode:
        print('동작 생성 오류를 확인하기 위해 멈추는 단계 :: ', shot, process.returncode, flush=True)
        sys.exit(process.returncode)
    print('동작 영상 생성 후 개별 검수를 기다리는 단계 :: ', shot, flush=True)
print('준비된 원본의 순차 동작 생성을 마치는 단계 :: ', options.seed, flush=True)
