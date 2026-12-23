import argparse
import hashlib
import json
import math
from pathlib import Path

import av

parser = argparse.ArgumentParser()
parser.add_argument('--finalize-review', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
selected = {'scene_03_05': 6.0, 'scene_04_01': 3.5, 'scene_05_04': None,
            'scene_06_02': None, 'scene_06_04': None,
            'scene_07_03': 6.0, 'scene_07_04': 4.0, 'scene_08_02': None,
            'scene_08_03': 2.25, 'scene_09_01': None, 'scene_09_04': None,
            'scene_12_01': None, 'scene_12_04': None}
rejected = {
    'scene_06_01': 'The bowl changes into a rectangular container during the walk.',
    'scene_10_02': 'A white piano key loses its rigid geometry during release.',
    'scene_02_01': 'Tray rigidity drifts over the complete generated take.',
    'scene_02_05': 'Two potato pieces merge during the motion.',
    'scene_04_02': 'An unrequested blue serving cart appears.',
    'scene_04_05': 'Bowls duplicate and an unrequested human sleeve appears.',
    'scene_05_02': 'An unrequested graphic frame and drawing appear.',
    'scene_05_03': 'Broken crayon pieces unnaturally join.',
    'scene_09_02': 'Falling petal remains suspended and final hand continuity fails.',
    'scene_09_03': 'Flower support becomes physically unclear after the hands move.',
    'scene_10_03': 'The moving fingers do not support a clean three-note key action.',
    'scene_11_02': 'A second giant human figure and vase appear.',
    'scene_11_03': 'Unrequested blue human clothing appears on the creature.',
    'scene_13_03': 'An unrequested blue graphic curve appears.',
    'scene_13_04': 'An unrequested illustrated face overlay appears.',
    'scene_14_05': 'An unrequested giant human hand appears.'}
accepted, decisions = {}, []
for metadata in sorted((EPISODE / 'motion').glob('*161f.json')):
    row = json.loads(metadata.read_text(encoding='utf-8'))
    shot = row['id']
    assert shot in selected or shot in rejected, shot
    if shot in rejected:
        if options.finalize_review:
            row['visual_review'] = 'rejected'
            row['reason'] = rejected[shot]
            metadata.write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding='utf-8')
        decisions.append({'id': shot, 'decision': 'rejected', 'reason': rejected[shot]})
        continue
    fps = row['fps']
    end = selected[shot] if selected[shot] is not None else row['frames'] / fps
    final_frame = min(row['frames'] - 1, math.ceil(end * fps) - 1)
    positions = {'first': 0, 'middle': final_frame // 2, 'last': final_frame}
    folder = EPISODE / 'review/motion_selected' / shot
    folder.mkdir(parents=True, exist_ok=True)
    if not options.finalize_review:
        with av.open(str(EPISODE / row['file'])) as container:
            for number, frame in enumerate(container.decode(video=0)):
                for label, wanted in positions.items():
                    if number == wanted:
                        frame.to_image().save(folder / (label + '.png'))
                if number >= final_frame:
                    break
    else:
        assert all((folder / (label + '.png')).is_file() for label in positions)
        with (EPISODE / row['file']).open('rb') as file:
            checksum = hashlib.file_digest(file, 'sha256').hexdigest()
        accepted[shot] = {'file': row['file'], 'sha256': checksum, 'trim_start': 0,
                          'trim_end': end, 'duration': end, 'fps': fps,
                          'visual_review': 'accepted', 'selected_native_frames_individually_viewed': True,
                          'reviewed_frames': positions, 'method': 'source identity, all one-second samples and native selected first/middle/last inspected',
                          'native_generated_motion': True, 'narration_modified': False}
        row['visual_review'] = 'accepted selected interval'
        row['accepted_interval_seconds'] = [0, end]
        metadata.write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding='utf-8')
    decisions.append({'id': shot, 'decision': 'selected interval', 'end': end, 'native_frames': positions})
assert len([row for row in decisions if row['decision'] == 'selected interval']) == len(selected)
if options.finalize_review:
    (EPISODE / 'motion/accepted.json').write_text(json.dumps(accepted, ensure_ascii=False, indent=2), encoding='utf-8')
    (EPISODE / 'review/motion_decisions.json').write_text(json.dumps(decisions, ensure_ascii=False, indent=2), encoding='utf-8')
print('선택한 동작 구간의 실제 프레임을 확인하는 단계 :: ', len(selected), len(rejected), options.finalize_review, flush=True)
