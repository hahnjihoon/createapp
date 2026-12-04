from pathlib import Path

base = Path(__file__).resolve().parents[2]
source = (base / '.tools/production/ep682_render_01.py').read_text(encoding='utf-8')
source = source.replace('(313, 412, 569, 597)', '(395, 412, 569, 597)').replace('(441, 439)', '(482, 439)').replace('(441, 578)', '(482, 578)')
source = source.replace('331 + x, 554 - min(80, (x / 214)', '414 + x, 554 - min(80, (x / 134)').replace('for x in range(0, 216, 3)', 'for x in range(0, 136, 3)')
for name in ['final_candidate', 'sequence', 'concat', 'encode_pass', 'encoding']:
    source = source.replace(name + '_01', name + '_02')
(base / '.tools/production/ep682_render_02.py').write_text(source, encoding='utf-8')
review = (base / '.tools/production/ep682_review_01.py').read_text(encoding='utf-8')
review = review.replace('decode_01.log', 'decode_02.log').replace('final_review_01.jpg', 'final_review_02.jpg').replace("'_01.png'", "'_02.png'").replace('.production/detail_review_', '.production/detail_review_r02_')
(base / '.tools/production/ep682_review_02.py').write_text(review, encoding='utf-8')
print('EP18 관제 그래프 위치 보정하는 단계 :: ', '02', flush=True)
