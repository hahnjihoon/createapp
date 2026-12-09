import copy
import hashlib
import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_3143_ep35'
source_path = Path('C:/Users/ais_j/.codex/attachments/8d69c1c5-5379-4c23-8bbe-1715b9cecdc5/Pasted text.txt')
shutil.copy2(source_path, root / 'source_script_02.txt')
old = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
p = copy.deepcopy(old)
p.update(title='EP.35 SCP 기밀 다큐멘터리 | SCP-3143 머피 로 VS SCP-3043 살인 타자기',
         subtitle='현실을 다시 쓰는 두 변칙 개체의 대결', revision='02',
         source_sha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),
         ending_seconds=5, maximum_duration_seconds=179.9,
         image_policy='기존 본편 이미지 22장과 썸네일 배경을 재사용합니다. 타자기 소개와 대결에 같은 기존 타자기 이미지를 사용하며 새로운 장면 이미지는 생성하지 않습니다.')
revisions = {
    2: [
        '또 다른 개체인 SCP-3043은, 입력한 내용대로 물리적 문서를 바꾸는 안전 등급의 타자기였습니다.',
        '그러나 자신의 지능과 기억 조작 능력은 숨기고 있었습니다.',
        '2005년 12월 14일, 제95기지의 기밀문서들이 무단으로 수정되기 시작했습니다.',
        '2분 만에, 기지 인원들의 기억과 감시 기록이 세 시간 동안 단절됐습니다.',
        old['scenes'][1]['sentences'][1]['text'],
        old['scenes'][1]['sentences'][2]['text'],
    ],
    3: [
        old['scenes'][2]['sentences'][0]['text'],
        '루이스는 숨겨진 능력을 알아내고, SCP-3043의 등급을 안전에서 케테르로 변경하려 했습니다.',
        '타자기는 정체가 드러나는 것을 막으려고, 그녀의 기억을 지우기 시작했습니다.',
        old['scenes'][2]['sentences'][3]['text'],
    ],
    4: [
        *[row['text'] for row in old['scenes'][3]['sentences'][:3]],
        '그는 최초의 단서였던 타자기 소리를 떠올리고, 루이스의 집무실로 향했습니다.',
    ],
    5: [
        old['scenes'][4]['sentences'][0]['text'],
        old['scenes'][4]['sentences'][1]['text'],
        '루이스를 지우려 한 타자기는 어거스트에게 거짓 기억을 심고, 그녀까지 조종해 머피 로를 제거하려 했습니다.',
        old['scenes'][4]['sentences'][3]['text'],
    ],
    6: [
        '타자기는 기존 이야기를 수정하고, 머피 로는 사건 전체를 자신이 주인공인 수사극으로 바꾸고 있었습니다.',
        '그 수사극에서 타자기는 범인으로 몰리며, 이야기의 주도권을 잃었습니다.',
        '궁지에 몰린 타자기는 자신의 기록과 사람들의 기억을 지우고, 스스로 격리되겠다고 제안했습니다.',
        '머피 로는 가능한 제안이라고 판단했지만, 받아들이지 않았습니다.',
        old['scenes'][5]['sentences'][3]['text'],
    ],
    7: [
        '현실이 복구됐고, SCP-3043은 무효화 등급으로 변경됐습니다.',
        '하지만 누구도 머피 로를 기억하지 못했습니다.',
        old['scenes'][6]['sentences'][1]['text'],
        '그가 재단을 구한 것인지, 자신이 재단을 구했다는 이야기를 만든 것인지는 끝내 밝혀지지 않았습니다.',
    ],
}
aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
aliases['2분'] = '이 분'
for scene in p['scenes']:
    if scene['id'] not in revisions:
        continue
    scene['sentences'] = []
    for text in revisions[scene['id']]:
        spoken = text
        for before, after in aliases.items():
            spoken = spoken.replace(before, after)
        scene['sentences'].append({'text': text, 'spoken': spoken})
p['scenes'][1]['title'] = '정체를 숨긴 타자기와 사라진 기억'
p['scenes'][5]['title'] = '두 변칙 개체의 능력 충돌'
intro = copy.deepcopy(next(shot for shot in p['shots'] if shot['id'] == 17))
intro.update(id=23,scene=2,name='typewriter_introduction',reused_from_shot=17)
p['shots'].insert(3,intro)
for shot in p['shots']:
    shot['clip'] = f'clips/revision_02/shot_{shot["id"]:02d}_{shot["name"]}_02.mp4'
    shot['frames'] = 0
p['exports'] = {'video':'scp_document_ep35_scp3143_vs_scp3043_02.mp4',
                'thumbnail':'thumbnail_ep35_scp3143_vs_scp3043_02.png'}
(root / 'clips/revision_02').mkdir(parents=True,exist_ok=True)
(root / 'project_02.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root / 'narration_script_02.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in p['scenes'])+'\n',encoding='utf-8')
(root / 'narration_delivery_02.txt').write_text('\n\n'.join('\n'.join(s['spoken'] for s in scene['sentences']) for scene in p['scenes'])+'\n',encoding='utf-8')
for extension in ('html','txt'):
    latest = root / f'exports/00_LATEST.{extension}'
    backup = root / f'exports/00_VERSION_01.{extension}'
    if latest.exists() and not backup.exists():
        shutil.copy2(latest,backup)
changes = {'revision':'02','base':'project_01.json','provided_source':'source_script_02.txt',
           'new_scene_images':0,'existing_unique_images':22,'main_cuts':23,
           'additions':['안전 등급 당시의 물리적 문서 변경 능력과 지능·기억 조작 은폐',
                        '무단 문서 수정 직후 2분 만에 시작된 3시간의 기억·감시 기록 공백',
                        '숨겨진 능력 발견과 재분류가 기억 삭제를 촉발한 이유',
                        '어거스트의 거짓 기억과 루이스의 행동 통제',
                        '기존 이야기 수정과 새로운 수사극 변환이 충돌한 사건의 경위',
                        '기록·기억 삭제 및 자진 격리 제안과 머피 로의 거절',
                        'SCP-3043의 무효화 등급, 두 개체의 제목·썸네일·엔딩 표기'],
           'narration_characters':sum(len(s['text']) for scene in p['scenes'] for s in scene['sentences']),
           'sentences':sum(len(scene['sentences']) for scene in p['scenes'])}
(root / 'revision_changes_02.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('EP35 추가 내용과 재사용할 장면을 정리하는 단계 :: ',changes['narration_characters'],changes['sentences'],flush=True)
