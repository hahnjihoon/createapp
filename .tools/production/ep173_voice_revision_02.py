import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_173'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
p['revision'] = '02'
p['voice']['rate'] = '+0%'
p['voice']['direction'] = '중후한 남성의 자연스러운 표준 낭독. 대사 간 공백을 짧게 유지하며 약 2분에 맞춰 구성. 음성을 느리게 늘이는 처리를 하지 않음.'
p['active_captions'] = '.production/captions_02.json'
p['active_narration'] = 'audio/narration_02.wav'
p['active_mix'] = 'audio/mix_02.wav'
p['active_narration_script'] = 'narration_script_02.txt'
(root / 'project_02.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(root / 'pronunciation_01.json', root / 'pronunciation_02.json')
for entry in p['dialogue']:
    source = root / 'audio' / (entry['id'] + '_source_01.mp3')
    if source.exists():
        shutil.copy2(source, source.with_name(entry['id'] + '_source_02.mp3'))
audio = (base / '.tools/production/ep173_audio_01.py').read_text(encoding='utf-8').replace('_01', '_02')
(base / '.tools/production/ep173_audio_02.py').write_text(audio, encoding='utf-8')
print('EP14 자연스러운 표준 낭독 설정 저장하는 단계 :: ', root, flush=True)
