import json
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
CORE = BASE / 'scp_document/production/scripts/narrate.py'
current = max((EPISODE / 'audio').glob('revision_*'), key=lambda path: int(path.name.split('_')[-1]))
mapping = json.loads((current / 'synthesis_request.json').read_text(encoding='utf-8'))['spoken_map']
source_scenes = json.loads((EPISODE / 'script/scenes.json').read_text(encoding='utf-8'))
attempts = {}
revision = int(current.name.split('_')[-1])
while not (current / 'synthesis_complete.json').exists():
    accepted = json.loads((current / 'accepted_units.json').read_text(encoding='utf-8')) if (current / 'accepted_units.json').exists() else []
    failed = []
    for review_path in sorted(current.glob('unit_*.review.json')):
        review = json.loads(review_path.read_text(encoding='utf-8'))
        if not review['passed']:
            failed.append((review_path, review))
    assert failed, current
    review_path, review = failed[0]
    metadata = json.loads(review_path.with_name(review_path.name.replace('.review.json', '.json')).read_text(encoding='utf-8'))
    display = next(scene['sentences'][0] for scene in source_scenes if scene['scene'] == metadata['scene'])
    attempts[display] = attempts.get(display, 0) + 1
    assert attempts[display] <= 3, ('문장별 재검토가 필요합니다', display, review)
    variation = display.rstrip('.!?') + ('. . .' if attempts[display] == 1 else ' ... ' if attempts[display] == 2 else '.\n')
    if attempts[display] >= 2:
        variation = variation.replace(',', ',\n')
    mapping[display] = variation
    revision += 1
    following = EPISODE / f'audio/revision_{revision:02}'
    assert not following.exists()
    following.mkdir()
    for unit in accepted:
        for source in current.glob(f"unit_{unit['unit']:03}.*"):
            target = following / source.name
            shutil.copy2(source, target)
            if source.suffix == '.json' and not source.name.endswith('.review.json'):
                entry = json.loads(target.read_text(encoding='utf-8'))
                for key in ['raw_wave', 'target_wave', 'generation_raw_wave']:
                    if key in entry:
                        entry[key] = entry[key].replace(str(current.resolve()), str(following.resolve()))
                target.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding='utf-8')
    map_path = EPISODE / f'script/spoken_map_{revision:02}.json'
    map_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding='utf-8')
    (following / 'revision_reason.json').write_text(json.dumps({'previous_revision': str(current),
        'sentence': display, 'source_words_changed': False, 'punctuation_only': True,
        'reason': 'Retain complete speech and obtain a verified silent boundary before the protection sentence.',
        'asr_review_preserved': str(review_path)}, ensure_ascii=False, indent=2), encoding='utf-8')
    current = following
    print('확인된 기존 음성을 보존하고 불확실한 문장을 재합성하는 단계 :: ', revision, len(accepted), display, flush=True)
    result = subprocess.run([sys.executable, '-X', 'utf8', '-u', str(CORE), '--scenes',
        str(EPISODE / 'script/scenes.json'), '--spoken-map', str(map_path), '--output-dir', str(current)])
    if result.returncode == 0:
        break
    if (current / 'synthesis_complete.json').exists():
        raise RuntimeError(('전체 음성 후처리 확인이 필요합니다', current, result.returncode))
assert (current / 'speaker_consistency.json').exists()
(EPISODE / 'audio/latest_complete.json').write_text(json.dumps({'directory': str(current),
    'tempo_factor': 1.0, 'voice_profile_unchanged': True, 'revision': revision}, indent=2), encoding='utf-8')
print('승인 음색의 전체 원고 합성을 완료하는 단계 :: ', current, flush=True)
