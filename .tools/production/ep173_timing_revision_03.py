import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/scp_173'
p = json.loads((root / 'project_02.json').read_text(encoding='utf-8'))
p['revision'] = '03'
p['scenes'][3]['head_seconds'] = 4.0
p['active_captions'] = '.production/captions_03.json'
p['active_narration'] = 'audio/narration_03.wav'
p['active_mix'] = 'audio/mix_03.wav'
p['active_narration_script'] = 'narration_script_03.txt'
p['deliverables']['final'] = 'exports/scp_document_ep14_scp173_02.mp4'
p['deliverables']['video_only'] = 'exports/video_only_02.mp4'
p['encoding'].pop('actual', None)
(root / 'project_03.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copy2(root / 'pronunciation_02.json', root / 'pronunciation_03.json')
for path in (root / 'audio').glob('*_source_02.mp3'):
    shutil.copy2(path, path.with_name(path.name.replace('_source_02', '_source_03')))
for path in (root / '.production').glob('scene_*_source_02.srt'):
    shutil.copy2(path, path.with_name(path.name.replace('_source_02', '_source_03')))
audio = (base / '.tools/production/ep173_audio_02.py').read_text(encoding='utf-8').replace('_02', '_03')
audio = audio.replace('    local=0.', '    local=scene.get("head_seconds",0.)\n    if local:\n        pieces.append(np.zeros(round(local*sample_rate)))')
(base / '.tools/production/ep173_audio_03.py').write_text(audio, encoding='utf-8')
plan = (base / '.tools/production/ep173_plan_01.py').read_text(encoding='utf-8').replace('project_02.json', 'project_03.json')
plan = plan.replace("stem = 'cut_' + str(number).zfill(2) + '_' + name + '_01'", "stem = 'cut_' + str(number).zfill(2) + '_' + name + ('_02' if scene['id'] == 4 else '_01')")
(base / '.tools/production/ep173_plan_03.py').write_text(plan, encoding='utf-8')
sound = (base / '.tools/production/ep173_sound_01.py').read_text(encoding='utf-8').replace('project_02.json', 'project_03.json').replace('sound_design_01.wav', 'sound_design_02.wav').replace('audio_mix_02.mp3', 'audio_mix_03.mp3').replace('sound_events_01.json', 'sound_events_02.json')
(base / '.tools/production/ep173_sound_02.py').write_text(sound, encoding='utf-8')
render = (base / '.tools/production/ep173_render_01.py').read_text(encoding='utf-8').replace('project_02.json', 'project_03.json').replace('captions_02.ass', 'captions_03.ass').replace('subtitles_01.srt', 'subtitles_02.srt').replace('concat_01.txt', 'concat_02.txt').replace('sequence_01.mp4', 'sequence_02.mp4').replace('encode_pass_01', 'encode_pass_02').replace('encoding_01.json', 'encoding_02.json')
(base / '.tools/production/ep173_render_02.py').write_text(render, encoding='utf-8')
publish = (base / '.tools/production/ep173_publish_01.py').read_text(encoding='utf-8').replace('project_02.json', 'project_03.json').replace('narration_02.mp3', 'narration_03.mp3').replace('audio_mix_02.mp3', 'audio_mix_03.mp3').replace('narration_script_02.txt', 'narration_script_03.txt').replace('subtitles_01.srt', 'subtitles_02.srt').replace('video_only_01.mp4', 'video_only_02.mp4').replace('gallery_01.html', 'gallery_02.html').replace('contact_sheet_01.jpg', 'contact_sheet_02.jpg')
publish = publish.replace('import math', 'import math\nimport re')
needle = "if 'EP.14 SCP-173' not in catalog:"
insert = "if 'EP.14 SCP-173' in catalog:\n    entry = 'EP.14 SCP-173 조각상 — ' + length + ' / ' + str(count) + '컷 / 남성 음성·독자 디자인 / ' + str(encoding['file_MB']) + 'MB\\nscp_173/exports/' + final + '\\n\\n'\n    revised = re.sub(r'EP\\.14 SCP-173[^\\n]*\\nscp_173/exports/[^\\n]*\\n\\n', lambda match: entry, catalog, count=1)\n    if revised != catalog:\n        number = int(latest.stem.split('_')[-1]) + 1\n        (root.parent / ('catalog_' + str(number).zfill(2) + '.txt')).write_text(revised, encoding='utf-8')\n"
publish = publish.replace(needle, insert + needle)
(base / '.tools/production/ep173_publish_02.py').write_text(publish, encoding='utf-8')
print('EP14 탑승 장면 타이밍 수정본 준비하는 단계 :: ', root, flush=True)
