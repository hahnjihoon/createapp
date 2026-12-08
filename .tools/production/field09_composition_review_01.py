
from pathlib import Path
import json
import math
import os

import numpy as np
from PIL import Image, ImageOps

base=Path(__file__).resolve().parents[2]
root=base/os.environ.get('SCP_FIELD_EPISODE_DIR', 'scp_document/video/scp_18906_ep09')
reviews=root/'.production/video_review'
plan=json.loads((root/'timeline_01.json').read_text(encoding='utf-8'))
samples=json.loads((reviews/'selected_frames_01.json').read_text(encoding='utf-8'))
index={frame: n+1 for n,frame in enumerate(samples)}
results=[]
for cut in plan:
    with Image.open(root/cut['image']) as source:
        original=ImageOps.fit(source.convert('L'), (960,540), Image.Resampling.LANCZOS)
    path=[]
    for position in (0,cut['frames']//2,cut['frames']-1):
        frame=cut['start_frame']+position
        with Image.open(reviews/f'{index[frame]:04d}.jpg') as shot:
            actual=shot.convert('L')
        if (cut['motion']=='ending' and position in (0,cut['frames']-1)) or (cut['motion']=='fade' and position==cut['frames']-1):
            assert np.asarray(actual).mean()<10, (cut['id'],position)
            path.append({'frame':frame,'fade':'black'})
            continue
        expected=original
        if cut['motion']=='push':
            zoom=1.003+.025*(1-math.cos(math.pi*position/(cut['frames']-1)))/2
            nw,nh=960/zoom,540/zoom
            x,y=(960-nw)*.5,(540-nh)*.47
            expected=expected.transform((960,540),Image.Transform.EXTENT,(x,y,x+nw,y+nh),Image.Resampling.BICUBIC)
        crop=(26,20,934,405)
        a=np.asarray(actual.crop(crop).resize((108,48)),dtype=np.float64).ravel()
        b=np.asarray(expected.crop(crop).resize((108,48)),dtype=np.float64).ravel()
        similarity=float(np.corrcoef(a,b)[0,1])
        assert similarity>.96, (cut['id'],position,similarity)
        path.append({'frame':frame,'composition_similarity':round(similarity,5)})
    results.append({'id':cut['id'],'image':cut['image'],'review':path})
(reviews/'composition_01.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
record_path=root/'production_record_01.json'
record=json.loads(record_path.read_text(encoding='utf-8'))
record['composition_checked_at_start_middle_end']=len(results)
record['selected_recaptures']=sum(not row['image'].endswith('_01.png') for row in results)
record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Checked source composition and encoded playback frames per cut',len(results)*3)

