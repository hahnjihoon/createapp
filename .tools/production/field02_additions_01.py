import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]/'scp_document/scp_18905'
p=json.loads((root/'project_01.json').read_text(encoding='utf-8'))
additions=[
    {'scene':1,'after_line':7,'text':'재단이 확보한 최초 자료는 건물 내부로 들어가 촬영한 영상이 아니었다. 외부에서 창문을 통해 확인한 모습뿐이었다.'},
    {'scene':3,'after_line':2,'text':'출입구를 가린 판재나 보수 흔적이 없다면, 이곳에서 사람이 어떻게 생활하는지부터 설명되지 않았다.'},
    {'scene':3,'after_line':9,'text':'외부 치수와 창문 너머의 깊이는 같은 공간을 설명해야 했다. 두 기록을 동시에 받아들이면 건물의 경계부터 맞지 않았다.'},
    {'scene':4,'after_line':13,'text':'실종 기록은 마이클의 나이를 증명했지만, 창문 안의 얼굴은 그 세월을 보여주지 않았다.'},
    {'scene':6,'after_line':7,'text':'관측 중 시계가 정상적으로 움직였다는 사실만으로, 실종 상태였던 23년 전체를 설명할 수는 없었다.'},
    {'scene':8,'after_line':9,'text':'신원 확인 결과가 일치한다는 것과, 건물에서 어떤 일이 일어났는지를 안다는 것은 별개의 문제였다.'},
    {'scene':9,'after_line':9,'text':'실시간 영상 두 개가 동시에 존재하는 이상, 어느 한쪽을 단순한 옛 기록으로 처리할 수 없었다.'},
    {'scene':10,'after_line':8,'text':'통제선은 사람들의 접근을 막을 수 있었다. 그러나 그 안에서 무엇이 일어나는지까지 설명해 주지는 못했다.'}
]
if not p.get('production_additions'):
    for scene in p['scenes']:
        revised=[];count=100
        for unit in scene['units']:
            revised.append(unit)
            for addition in additions:
                if addition['scene']==scene['id'] and unit.get('line')==addition['after_line']:
                    count+=1
                    revised.append({'type':'narration','line':count,'text':addition['text'],'source':'production_addition'})
        scene['units']=revised
    p['production_additions']={'reason':'기존 최소 10분 조건에 맞추되 공백으로 길이를 채우지 않고 기존 단서에 근거한 짧은 해설을 보완. 원문 125문장 전부 보존. 결말 설명 추가 없음.','paragraphs':additions}
    (root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'production_additions_01.json').write_text(json.dumps(additions,ensure_ascii=False,indent=2),encoding='utf-8')
print('FIELD FILES 2화 원문 보존 해설 보완하는 단계 :: ',len(additions),flush=True)
