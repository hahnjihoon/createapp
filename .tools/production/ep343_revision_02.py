from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep343_render_01.py').read_text(encoding='utf-8')
for name in ['final_candidate', 'sequence', 'concat', 'encode_pass', 'encoding']:
    source = source.replace(name + '_01', name + '_02')
(base / '.tools/production/ep343_render_02.py').write_text(source, encoding='utf-8')
review = (base / '.tools/production/ep343_review_01.py').read_text(encoding='utf-8')
review = review.replace('decode_01.log', 'decode_02.log').replace('final_review_01.jpg', 'final_review_02.jpg').replace("'_01.png'", "'_02.png'").replace('.production/detail_review_', '.production/detail_review_r02_')
(base / '.tools/production/ep343_review_02.py').write_text(review, encoding='utf-8')
print('EP17 보정본 렌더러 저장하는 단계 :: ', '02', flush=True)
