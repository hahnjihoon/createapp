import json
import subprocess
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
SCRIPTS = Path(__file__).resolve().parent
PYTHON = BASE / '.tools/media/Scripts/python.exe'
voice = EPISODE / 'audio/revision_02'
while not all((voice / name).exists() for name in ['timing.json', 'speaker_consistency.json', 'narration_prepared.wav']):
    print('전체 음성과 화자 검사 완료를 기다리는 단계 :: ', voice, flush=True)
    time.sleep(15)
speaker = json.loads((voice / 'speaker_consistency.json').read_text(encoding='utf-8'))
assert speaker['full_duration_covered'] and not speaker['manual_followup_required']
print('전체 음성의 화자 대조 결과를 확인하는 단계 :: ', speaker['minimum_reference_cosine'], speaker['minimum_pairwise_cosine'], flush=True)
subprocess.run([str(PYTHON), '-X', 'utf8', '-u', str(SCRIPTS / 'produce.py'), 'timeline'], check=True)
subprocess.run([str(PYTHON), '-X', 'utf8', '-u', str(SCRIPTS / 'produce.py'), 'captions'], check=True)
subprocess.run([str(PYTHON), '-X', 'utf8', '-u', str(SCRIPTS / 'soundscape.py')], check=True)
subprocess.run([str(PYTHON), '-X', 'utf8', '-u', str(SCRIPTS / 'produce.py'), 'encode', '--wait-for-images'], check=True)
