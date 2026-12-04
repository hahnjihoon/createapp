from pathlib import Path

base = Path(__file__).resolve().parents[2]
render = (base / '.tools/production/ep231_render_01.py').read_text(encoding='utf-8')
render = render.replace("min(end, p['speech_end'])", "min(end, p['speech_end'], duration - 2.0)")
render = render.replace("events.append((start, end, 'Title', '{\\\\pos(490,725)\\\\fs35}SCP-231-7'))", "events.append((start, min(end, duration - 2.0), 'Title', '{\\\\pos(490,725)\\\\fs35}SCP-231-7'))")
render = render.replace('final_candidate_01.mp4', 'final_candidate_02.mp4').replace('captions_01.ass', 'captions_02.ass').replace('concat_01.txt', 'concat_02.txt').replace('sequence_01.mp4', 'sequence_02.mp4').replace('encode_pass_01', 'encode_pass_02').replace('encoding_01.json', 'encoding_02.json')
(base / '.tools/production/ep231_render_02.py').write_text(render, encoding='utf-8')
print('EP15 마지막 문구 전환 정리하는 단계 :: ', base / '.tools/production/ep231_render_02.py', flush=True)
