import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = (BASE / 'scp_document/video/scp_5888_ep13').resolve()
SCRIPTS = Path(__file__).resolve().parent
ARCHIVE = EPISODE / 'work/revisions/revision_01'
assert EPISODE.is_relative_to(BASE.resolve()) and not ARCHIVE.exists()
for script in [SCRIPTS / 'produce.py', SCRIPTS / 'finalize.py', SCRIPTS / 'verify.py']:
    ast.parse(script.read_text(encoding='utf-8'))
previous = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
previous_ass = (EPISODE / 'exports/SCP5888_EP13_subtitles_01.ass').read_text(encoding='utf-8')
jobs = []
for relative in [
    'exports/SCP5888_EP13_documentary_01.mp4', 'exports/SCP5888_EP13_subtitles_01.ass',
    'exports/SCP5888_EP13_subtitles_01.srt', 'timeline/timeline_01.json',
    'work/final_mux_complete.json', 'work/final_mux.log', 'work/concat_final.txt',
    'review/actual_frame_checks.json', 'review/final_probe.json', 'review/final_decode.log',
    'review/final_audio_measurement.json', 'review/caption_bounds.json', 'review/visual_review.json'
]:
    source = (EPISODE / relative).resolve()
    if source.exists():
        jobs.append((source, ARCHIVE / relative))
for relative in ['review/actual_frames', 'review/caption_masks', 'review/scene_pages']:
    for source in (EPISODE / relative).rglob('*'):
        if source.is_file():
            jobs.append((source.resolve(), ARCHIVE / source.relative_to(EPISODE)))
for source in (EPISODE / 'work/segments').glob('scene*.complete.json'):
    target = ARCHIVE / source.relative_to(EPISODE)
    assert source.resolve().is_relative_to(EPISODE) and target.resolve().is_relative_to(ARCHIVE)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
for source, target in jobs:
    assert source.is_relative_to(EPISODE) and target.resolve().is_relative_to(ARCHIVE)
    assert source.is_file() and not target.exists(), (source, target)
for source, target in jobs:
    target.parent.mkdir(parents=True, exist_ok=True)
    source.replace(target)
print('이전 출력과 확인 기록을 보존하는 단계 :: ', len(jobs), flush=True)
subprocess.run([sys.executable, str(SCRIPTS / 'produce.py'), 'timeline'], check=True)
current = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
assert previous['shots'] == current['shots'] and previous['sentences'] == current['sentences']
assert previous['total_frames'] == current['total_frames'] == 32629
assert len(previous['captions']) == len(current['captions']) == 261
current_ass = (EPISODE / 'exports/SCP5888_EP13_subtitles_01.ass').read_text(encoding='utf-8')
assert previous_ass.split('[Events]')[0] == current_ass.split('[Events]')[0]
caption_hash = hashlib.sha256((EPISODE / 'exports/SCP5888_EP13_subtitles_01.ass').read_bytes()).hexdigest()
revision = {'reason': 'semantic caption boundaries in 16 long sentences', 'voice_changed': False,
            'music_changed': False, 'images_changed': False, 'shot_times_changed': False,
            'reused_identical_shots': [], 'rerendered_shots': []}
for shot in current['shots']:
    event_sets = []
    for timeline in [previous, current]:
        events = []
        for caption in timeline['captions']:
            start, end = round(caption['start'] * 100), round(caption['end'] * 100)
            if start * 30 < shot['last'] * 100 and end * 30 > shot['first'] * 100:
                events.append((start, end, caption['text']))
        event_sets.append(events)
    checkpoint = EPISODE / 'work/segments' / (shot['id'] + '.complete.json')
    identity = json.loads(checkpoint.read_text(encoding='utf-8'))
    assert identity['first'] == shot['first'] and identity['last'] == shot['last']
    assert hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest() == identity['image_sha256']
    if event_sets[0] == event_sets[1]:
        identity['caption_sha256'] = caption_hash
        checkpoint.write_text(json.dumps(identity, indent=2), encoding='utf-8')
        revision['reused_identical_shots'].append(shot['id'])
    else:
        revision['rerendered_shots'].append(shot['id'])
        for suffix in ['.mp4', '.log', '.complete.json']:
            source = EPISODE / 'work/segments' / (shot['id'] + suffix)
            target = ARCHIVE / source.relative_to(EPISODE)
            assert source.resolve().is_relative_to(EPISODE) and target.resolve().is_relative_to(ARCHIVE)
            if suffix == '.complete.json':
                assert target.read_bytes() == source.read_bytes()
                source.unlink()
            elif source.exists():
                assert not target.exists()
                source.replace(target)
(EPISODE / 'review/caption_revision_02.json').write_text(json.dumps(revision, indent=2), encoding='utf-8')
print('자막이 실제로 달라지는 컷만 다시 저장하는 단계 :: ', len(revision['rerendered_shots']), flush=True)
for script, arguments in [('produce.py', ['captions']), ('produce.py', ['encode']),
                          ('finalize.py', []), ('verify.py', []), ('review_pages.py', [])]:
    subprocess.run([sys.executable, str(SCRIPTS / script), *arguments], check=True)
print('수정 자막과 전체 결과 확인을 완료하는 단계 :: ', current['duration'], flush=True)
