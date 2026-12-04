import asyncio
import hashlib
import itertools
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np
from PIL import Image, ImageOps

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_7589'
stage = sys.argv[1]
sr = 48000
ff = str(base / '.tools/production/field_files/common_01/ffmpeg-win-x86_64-v7.1.exe')

if stage == 'setup':
    for name in ['audio', 'images', 'references', 'prompts', 'exports', '.production']:
        (root / name).mkdir(parents=True, exist_ok=True)
    source_path = Path('C:/Users/ais_j/.codex/attachments/1c947bc1-fa0b-483a-93f9-c1342fff0beb/Pasted text.txt')
    shutil.copy2(source_path, root / 'source_script_01.txt')
    source = source_path.read_text(encoding='utf-8')
    parts = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    scenes = []
    for i in range(1, len(parts), 3):
        sid, title, body = int(parts[i]), parts[i + 1], parts[i + 2]
        if sid == 16:
            continue
        units = []
        for block in re.findall('“(.*?)”', body, re.S):
            for paragraph in re.split(r'\n\s*\n', block.strip()):
                text = ' '.join(paragraph.split())
                if text:
                    item = {'type': 'narration', 'line': len(units) + 1, 'text': text, 'origin': 'provided_script'}
                    if text == '너희 재단은 이미 선택을 끝냈다.':
                        item['speaker'] = 'DRACULA'
                    units.append(item)
        scenes.append({'id': sid, 'title': title, 'source_directions': body.split('나레이션', 1)[0], 'units': units})
    extras = {
        1: [(2, '경광등 아래에서 경찰은 주민들을 골목 밖으로 물렸다. 구조대가 남긴 자리에는 젖은 돌길과 급하게 닫힌 집들의 문만 남았다.'), (4, '병원 직원은 금속 침대 가까이에서 움직임을 발견했다. 덮개 아래 손가락이 접혔고, 뒤이어 감겨 있던 눈이 열렸다.'), (6, '직원이 복도로 돌아왔을 때 침대는 비어 있었다. 바닥에는 흰 천이 떨어져 있었고, 바깥으로 이어지는 문이 천천히 흔들렸다.'), (7, '젖은 도로에는 맨발의 발자국이 이어졌다. 골목 반대편에서 기다리던 사람들이 그를 바라보았지만, 아무도 놀라거나 도망치지 않았다.'), (8, '그들은 마을의 불빛을 등지고 숲 쪽으로 사라졌다. 멀리 떨어진 고성의 창에는 아직 불이 켜져 있었다.')],
        2: [(1, '에단이 통제선 안쪽을 확인하는 동안 노라는 현장 인력에게 검체를 인계받았다. 두 사람은 같은 골목을 서로 다른 방향에서 살폈다.'), (2, '깨진 창문보다 더 높은 벽면에도 흔적이 남아 있었다. 에단은 지붕의 가장자리에 걸린 소지품을 발견하고 그 아래의 이동 경로를 되짚었다.'), (4, '병원에는 비어 있는 침대가 여러 개였다. 누군가 한 사람을 옮겨 간 흔적이라기에는 사라진 대상과 출입구가 너무 많았다.'), (8, '노라는 장비의 수치와 감시 영상 속 움직임을 함께 대조했다. 기계가 조용해진 뒤에도 영상 속 사람은 자기 힘으로 침대에서 일어나고 있었다.'), (9, '창밖 지붕 위에 여성이 서 있었다. 에단이 시선을 돌렸다가 다시 확인했을 때, 빗물이 흐르는 기와 위에는 아무도 남아 있지 않았다.')],
        3: [(2, '노라는 의료 장비의 연결 상태부터 확인했다. 대상의 손목에서도 맥박은 잡히지 않았지만, 유리 너머의 시선은 분명 그녀의 움직임을 따라왔다.'), (4, '남성의 표정에는 혼란이 먼저 나타났다. 그는 방 안을 둘러보고 자기 손을 내려다보았다. 기억이 남아 있다는 사실이 지금의 상태를 이해하게 해주지는 못했다.'), (5, '그가 유리에 손을 대자 손끝 주변으로 작은 균열이 생겼다. 에단은 관찰 위치를 바꾸며 노라가 출입구 쪽으로 물러날 공간을 확보했다.'), (7, '거울에는 침대와 벽, 조명이 그대로 비쳤다. 그 앞에 서 있는 남성의 자리만 비어 있었다. 두 사람은 실제 공간과 반사면을 같은 위치에서 확인했다.'), (11, '격리된 남성이 갑자기 벽 너머를 바라보았다. 다른 방의 대상도 같은 방향으로 고개를 돌렸다. 두 사람 사이에는 직접 신호를 주고받을 통로가 없었다.')],
        4: [(3, '노라는 사라진 사람과 병원에 남은 사람을 분리해 추적했다. 혈액 손실이라는 공통점만으로는, 그 뒤에 일어난 서로 다른 결과를 설명할 수 없었다.'), (5, '변화는 각기 다른 집과 병실에서 나타났다. 같은 건물에 모여 있지 않은 사람들이 비슷한 순서로 창백해지고, 이후 행방을 감추었다.'), (8, '새로 변한 개체가 다른 골목의 인물과 합류했다. 다음 밤에는 그 곁에 또 다른 사람이 나타났다. 확산의 경로는 최초 사건이 발생한 장소에서 계속 멀어졌다.'), (10, '한 여성은 집 안의 가족사진 앞에 멈춰 섰다. 익숙한 얼굴을 알아보는 표정이 잠시 남았지만, 붉어진 눈동자는 곧 현관 바깥으로 향했다.'), (13, '조사대 위의 사진에서 에단은 같은 검은 외투를 찾아냈다. 서로 다른 피해자의 마지막 동선에, 정체를 드러내지 않은 남성의 모습이 겹치고 있었다.')],
        5: [(3, '노라는 서로 다른 시대의 자료를 나란히 펼쳤다. 복장과 촬영 방식은 달라졌지만, 눈과 코, 얼굴의 골격은 같은 인물을 가리키고 있었다.'), (4, '과거의 성벽과 연회장은 그가 오래전부터 이 지역과 관계를 맺어 왔음을 보여주었다. 다만 기록의 공백 때문에 그가 말한 이력을 모두 확인할 수는 없었다.'), (6, '연구실에서 그는 의료진과 같은 높이로 마주 앉아 있었다. 재단과의 접촉이 처음부터 강제 포획으로 시작된 것은 아니라는 기록이었다.'), (8, '억제 장치를 착용한 모습과 혈액 용기를 외면하는 모습은 같은 연구의 일부였다. 노라는 갈망을 억제한 결과와 다른 변칙 능력이 남아 있다는 사실을 따로 보았다.'), (10, '현재의 격리실에는 대상도 의료진도 없었다. 바닥에 남은 억제 장치에서 시선을 옮기면, 그의 흔적은 다시 루마니아의 고성으로 이어졌다.')],
        6: [(2, '교회 안의 나무 의자에는 오래된 먼지가 쌓여 있었다. 그러나 지하로 내려가는 계단의 일부는 최근 여러 사람이 오간 듯 닳아 있었다.'), (3, '돌벽 사이에 놓인 현대식 보관 장비는 이 공간이 버려진 묘지가 아니라는 증거였다. 오래된 석관 곁에서도 전원등이 계속 켜져 있었다.'), (5, '노라는 난간 아래의 얼굴을 따라 시선을 옮겼다. 병원에서 사라진 사람의 모습이 군중 안에 있었다. 그는 다른 개체들 곁에서 검은 외투를 받아 입고 있었다.'), (7, '오래된 개체들은 자리를 지켰고 새로 들어온 사람들은 안내에 따라 이동했다. 출입구와 통로마다 역할이 나뉘어 있었고, 움직임에는 일정한 순서가 있었다.'), (11, '그 순간 아래쪽의 고개들이 동시에 들렸다. 에단과 노라는 난간 뒤로 몸을 낮췄다. 발걸음이 가까워지는 동안 두 사람은 빛이 닿지 않는 출구로 이동했다.')],
        7: [(1, '시설 바깥의 철책은 여전히 서 있었지만 안쪽 복도에서는 비상등만 돌아갔다. 열려 있는 수용실과 파손된 장비가 같은 방향으로 이어져 있었다.'), (2, '바닥에는 떨어진 식별 장치들이 남아 있었다. 탈출자들은 단순히 문을 통과한 것이 아니라, 자신들을 관리하던 장비까지 버리고 떠난 상태였다.'), (3, '에단은 영상 속 녹색 재킷을 먼저 알아보았다. 얼굴이 드러난 뒤에는 노라도 화면에서 눈을 떼지 못했다. 케일럽은 다른 탈출자들과 함께 움직이고 있었다.'), (7, '바르가는 인간의 모습을 유지한 채 사람들을 이끌었다. 뒤따르는 이들은 서로 다른 옷을 입고 있었지만, 눈 덮인 출입로를 향해 한 방향으로 나아갔다.'), (10, '시설에서 시작된 이동 경로는 주변 숲의 흔적과 연결되었다. 흩어진 도주로처럼 보이던 자국들이 루마니아의 같은 산악 지대로 모이고 있었다.')],
        8: [(2, '과거의 관측에서도 완전히 변한 개체는 인간의 말과 판단을 이어가지 못했다. 거대한 몸과 강한 회복 능력이 있어도 자기 행동을 통제한다는 뜻은 아니었다.'), (3, '통제관이 다가가자 거대한 늑대인간이 고개를 낮췄다. 상대를 붙잡는 장비보다 먼저, 시선과 자세의 변화가 관측되고 있었다.'), (5, '현대의 격리 시설에서도 비슷한 구도가 반복됐다. 늑대인간들은 관리 구역에 섰고, 그 앞에는 같은 종족이 아닌 흡혈성 통제관이 있었다.'), (8, '재단의 통제 체계와 지금 루마니아에서 집결하는 군단은 구분해야 했다. 같은 종류의 능력이 등장한다고 해서 명령을 내리는 주체까지 같아지는 것은 아니었다.'), (11, '폐광으로 돌아온 바르가는 부서진 식별 장치를 바닥에 던졌다. 반대편 고성에서 드라큘라는 오래된 벽화 속 늑대인간을 내려다보고 있었다.')],
        9: [(2, '성문 안으로 들어가는 차량에서는 서로 다른 사람들이 내렸다. 그들을 맞이한 개체들은 말없이 길을 열었고, 도착한 사람들은 지하로 내려갔다.'), (4, '에단과 노라는 높은 통로에서 아래를 살폈다. 왕좌 주변의 오래된 개체들은 움직임이 적었지만, 새로 들어온 사람들은 그들의 지시에 맞춰 자리를 옮겼다.'), (5, '드라큘라의 오른손에는 검은 반지가 있었다. 바로 옆에 놓인 왕관의 붉은 보석이 밝아지는 순간, 연회장의 시선이 한곳으로 모였다.'), (7, '반응은 가장 가까운 무리에서 끝나지 않았다. 떨어진 통로와 다른 지하 공간에서도 같은 자세 변화가 이어졌다. 노라는 빛이 켜지는 순간과 개체들의 반응을 기록했다.'), (11, '드라큘라가 고개를 들어 두 사람이 있는 방향을 바라보았다. 에단은 노라를 난간 안쪽으로 당겼다. 두 사람은 움직임을 멈춘 채 아래의 반응을 기다렸다.')],
        10: [(2, '폐광에는 탈출 당시의 복장을 그대로 입은 사람과 뒤늦게 합류한 사람들이 섞여 있었다. 모닥불과 임시 침상 사이로 더 많은 발걸음이 들어오고 있었다.'), (5, '바르가는 오래된 흡혈성 귀족의 초상화를 불에 밀어 넣었다. 그를 둘러싼 사람들은 종이가 타는 동안 자리를 떠나지 않았다.'), (6, '그가 갱도 밖으로 나오자 몸의 형태가 바뀌기 시작했다. 손끝이 길어지고 어깨가 넓어졌다. 왼쪽 얼굴의 흉터는 자라나는 흰 털 사이에도 남아 있었다.'), (7, '변신이 끝난 바르가 앞에서 다른 개체들이 뒤로 물러섰다. 포효는 분명했지만 인간의 말은 이어지지 않았다. 전쟁을 계획하던 판단은 인간 상태에서 이루어진 것이었다.'), (12, '케일럽은 무리에서 떨어져 아래쪽 마을을 바라보았다. 집들의 불빛은 아직 켜져 있었다. 그는 그곳까지 위험이 번지기 전에 조사자들을 다시 만나야 했다.')],
        11: [(2, '철도역과 폐쇄된 숙소, 도시의 좁은 골목에서도 같은 흔적이 나타났다. 개체들은 사람들 사이를 이동했고, 나중에는 고성으로 향하는 동선에 합류했다.'), (4, '지하 의료 공간에는 서로 다른 얼굴의 사람들이 누워 있었다. 눈을 뜬 이들은 주변을 살폈고, 어떤 사람은 손에 남은 결혼반지를 계속 만지고 있었다.'), (6, '기억은 남아 있었지만 행동의 자유까지 보장되지는 않았다. 드라큘라가 들어와 왕관을 들어 올리자, 혼란스러워하던 시선들마저 같은 방향으로 고정됐다.'), (9, '추가로 확인된 얼굴들을 겹쳐 보아도 같은 사람의 중복 기록은 아니었다. 노라는 지역마다 다른 실종자들과 실제로 관찰된 개체들을 하나씩 대조했다.'), (12, '연회장으로 들어오는 줄은 계속 이어졌다. 검은 외투를 받은 개체들이 자리를 메우면서, 처음 비어 있던 돌바닥은 사람들의 그림자로 가득 찼다.')],
        12: [(1, '노라가 석판의 문양을 확인하던 순간 복도의 촛불이 흔들렸다. 에단은 출입구로 몸을 돌렸다. 문 앞에 선 개체 뒤로 다른 발소리가 다가오고 있었다.'), (2, '두 사람이 물러설 틈보다 접근이 빨랐다. 에단이 노라를 옆으로 밀어낸 자리에 가구가 부서졌고, 다른 방향에서는 또 다른 개체가 길을 막았다.'), (5, '푸른빛이 복도에 퍼지자 가까이 있던 개체가 거리를 벌렸다. 노라는 그 짧은 틈에 에단의 몸을 받쳤고, 에단은 발을 디디며 다시 출구 쪽을 살폈다.'), (7, '드라큘라가 나타나자 뒤쫓던 발걸음이 멎었다. 방금까지 공격하던 존재들이 같은 복도에서 멈췄다. 두 사람 앞의 통로는 그의 움직임에 따라 열리고 있었다.'), (14, '드라큘라가 손을 내리자 개체들이 양옆으로 물러났다. 에단과 노라는 서로의 위치를 놓치지 않은 채 그 사이를 빠져나왔다. 그는 끝까지 두 사람을 바라보고 있었다.')],
        13: [(1, '노라는 에단의 오른팔에 붕대를 다시 감았다. 에단은 그녀의 손에 남은 작은 상처를 발견하고 치료 도구를 건넸다. 두 사람은 짧게 눈을 맞춘 뒤 다시 자료를 펼쳤다.'), (2, '산림 오두막의 문이 열리자 녹색 재킷이 먼저 보였다. 케일럽은 혼자 들어왔다. 에단과 노라는 그가 앉을 자리를 확보하고 바깥의 접근로를 확인했다.'), (4, '케일럽은 탁자 위 지형도에서 고성과 폐광을 짚었다. 두 지점 사이에는 넓은 산악 분지가 있었고, 그 가장자리마다 사람들이 사는 마을이 이어졌다.'), (8, '마을에서는 식당 문이 열려 있었고 주민들이 상점을 정리하고 있었다. 산 위의 집결은 보이지 않았지만, 충돌이 번질 수 있는 길은 그들의 집과 연결되어 있었다.'), (12, '노라는 창밖에서 차오르는 달을 확인했다. 에단은 통신 장비를 챙겼다. 누가 먼저 공격할지를 알아내는 일보다 주민들을 먼저 옮기는 일이 급했다.')],
        14: [(2, '무전이 끝난 뒤 에단은 곧바로 답하지 않았다. 그는 통신 장비를 내려놓고 노라를 바라보았다. 관찰을 계속하라는 명령은 주민을 옮길 시간을 늘려주지 않았다.'), (5, '다른 시설의 관측 인력은 고성과 폐광의 실제 영상을 번갈아 살폈다. 조사자들이 현장에서 본 위협이, 그곳에서는 비교해야 할 관측 대상이 되고 있었다.'), (8, '현지 인력은 차량의 문을 열고 주민들의 탑승을 도왔다. 에단은 접근로를 살폈고 노라는 남은 사람들을 확인했다. 짐을 든 가족들이 건물 밖으로 나오고 있었다.'), (10, '노라는 왕관의 연결을 약화시킬 장비를 손에 고정했다. 장치에는 작동등이 켜졌지만, 실제로 어디까지 영향을 줄 수 있을지는 현장에서 확인해야 했다.'), (13, '에단은 보호 장비를 조이고 노라의 장비가 걸리지 않는지 확인했다. 노라는 그의 팔에 감긴 붕대를 살폈다. 두 사람은 각자의 일을 마친 뒤 같은 출입구로 향했다.')],
        15: [(4, '성문의 철제 문이 열렸다. 검은 외투를 입은 개체들이 계단과 광장에서 내려왔고, 왕관을 쓴 드라큘라가 나타나자 모두 같은 방향으로 고개를 들었다.'), (7, '폐광 바깥에서는 어깨와 팔이 커지고 털이 자라났다. 검은색과 갈색, 회색의 거대한 몸들이 숲 사이에 섰다. 바르가의 흰 털은 그 가운데서도 분명하게 드러났다.'), (10, '케일럽도 더는 인간의 모습을 붙잡지 못했다. 녹색 재킷이 찢어지고 검은 털이 드러났다. 그가 남긴 경고를 실행할 수 있는 사람은 이제 산 아래의 두 조사자였다.'), (11, '차량이 멈추자 에단과 노라는 장비를 챙겨 밖으로 나왔다. 에단이 잠시 내민 손을 노라가 잡았다. 두 사람은 곧 손을 놓고 분지 쪽으로 시선을 돌렸다.'), (15, '분지 한쪽에는 검은 외투를 입은 군단이, 반대편 숲에는 거대한 늑대인간들이 펼쳐졌다. 두 사람은 그 사이로 이어지는 길을 바라보며 장비를 다시 잡았다.')]
    }
    for scene in scenes:
        original = scene['units']
        scene['units'] = []
        for unit in original:
            scene['units'].append(unit)
            for number, (after, text) in enumerate(extras[scene['id']], 201):
                if after == unit['line']:
                    scene['units'].append({'type': 'narration', 'line': number, 'after': after, 'text': text, 'origin': 'supplemental_visual_action'})
    p = {'series': 'SCP: FIELD FILES', 'episode': '06', 'revision': '01', 'scp_number': '7589', 'title': 'SCP: FIELD FILES EP.06 — SCP-7589', 'subtitle': '뱀파이어', 'tagline': '피의 전쟁 : 전쟁의 서막', 'english_title': 'A CURE FOR DRACULA', 'width': 3840, 'height': 2160, 'fps': 30, 'object_class': 'KETER', 'target_duration': 1200, 'voice': {'name': 'ko-KR-HyunsuMultilingualNeural', 'rate': '+29%', 'pitch': '-16Hz', 'basis': 'EP05 수정본 +17%보다 약 10% 빠르게'}, 'scenes': scenes, 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(), 'source_preserved_exactly': True, 'visual_policy': '매 컷 신규 실사 이미지. 이미지 반복 없음. 일반 3~5초, 위기 2~3초. 중간 텍스트 전용 화면과 파트 구분 없음. 고정 엔딩 15초만 검정 배경. 안정적인 카메라 이동과 국소 환경 효과. 전체 일렁임과 카메라 떨림 없음.', 'narrative_policy': '제공 원문 전체 유지. 부족한 분량은 제공 화면 연출의 행동과 단서로 보완. 군단의 실제 충돌 직전 종료. 드라큘라와 O5-2는 다른 존재. 원작과 창작 각색을 출처에 구분.', 'deliverables': {'final': 'exports/scp_field_files_ep06_scp7589_01.mp4', 'thumbnail': 'exports/thumbnail_field_ep06_scp7589_01.png'}}
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    old = base / 'scp_document/video/scp_6824/references'
    for name in ['character_master_01.png', 'nora_master_01.png', 'caleb_master_01.png', 'black_wolf_master_01.png', 'scp_logo_01.png', 'ending_sound_01.wav']:
        shutil.copy2(old / name, root / 'references' / name)
    profile_blocks = re.split(r'(?m)^CHARACTER \d+ — ', source)[1:]
    for block in profile_blocks:
        match = re.search(r'CHARACTER ID: (\S+)', block)
        if match and match[1] in ['SCP7589_DRACULA', 'ADRIAN_VARGA_WHITE_WOLF']:
            target = base / '.tools/production/field_files/characters' / match[1]
            target.mkdir(exist_ok=True)
            (target / 'profile_01.txt').write_text(block.split('3. 변칙 개체 및 군단 설정', 1)[0].strip() + '\n', encoding='utf-8')
    aliases = {'SCP-7589-1A': '에스씨피 칠오팔구 다시 일 에이', 'SCP-7589-1B': '에스씨피 칠오팔구 다시 일 비', 'SCP-7589-1': '에스씨피 칠오팔구 다시 일', 'SCP-7589-2': '에스씨피 칠오팔구 다시 이', 'SCP-7589': '에스씨피 칠오팔구', 'SCP-6824': '에스씨피 육팔이사', 'O5-2': '오 파이브 투', '2020년': '이천이십 년', '68명': '예순여덟 명', '12명': '열두 명', '47명': '마흔일곱 명', '300명': '삼백 명'}
    (root / 'pronunciation_01.json').write_text(json.dumps(aliases, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 원문과 고정 인물 준비하는 단계 :: ', len(scenes), sum(len(s['units']) for s in scenes), flush=True)

if stage == 'audio':
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    aliases = json.loads((root / 'pronunciation_01.json').read_text(encoding='utf-8'))
    jobs = [{'key': f"s{s['id']:02d}_l{u['line']:02d}", 'scene': s['id'], 'unit': u} for s in p['scenes'] for u in s['units']]

    async def main():
        semaphore = asyncio.Semaphore(4)
        completed = 0

        async def generate(job):
            nonlocal completed
            path = root / '.production' / (job['key'] + '_source_01.mp3')
            if path.exists() and path.stat().st_size > 1000:
                completed += 1
                return
            spoken = job['unit']['text']
            for original in sorted(aliases, key=len, reverse=True):
                spoken = spoken.replace(original, aliases[original])
            dialogue = job['unit'].get('speaker') == 'DRACULA'
            async with semaphore:
                for attempt in range(8):
                    try:
                        request = edge_tts.Communicate(spoken, p['voice']['name'], rate='+7%' if dialogue else p['voice']['rate'], pitch='-23Hz' if dialogue else p['voice']['pitch'], connect_timeout=12, receive_timeout=24)
                        await asyncio.wait_for(request.save(str(path)), timeout=38)
                        if path.stat().st_size < 1000:
                            raise RuntimeError('음성 응답 없음')
                        completed += 1
                        print('FIELD FILES 6화 원문과 행동 해설 음성 생성하는 단계 :: ', completed, len(jobs), job['key'], flush=True)
                        return
                    except Exception as error:
                        print('FIELD FILES 6화 음성 연결 재시도하는 단계 :: ', job['key'], attempt + 1, type(error).__name__, flush=True)
                        await asyncio.sleep(1 + attempt)
                raise RuntimeError('음성 생성 실패: ' + job['key'])

        results = await asyncio.gather(*(generate(job) for job in jobs), return_exceptions=True)
        failures = [str(r) for r in results if isinstance(r, Exception)]
        if failures:
            raise RuntimeError(str(failures))

    asyncio.run(main())
    durations = []
    for job in jobs:
        raw = subprocess.run([ff, '-v', 'error', '-i', str(root / '.production' / (job['key'] + '_source_01.mp3')), '-f', 'f32le', '-ar', str(sr), '-ac', '1', 'pipe:1'], stdout=subprocess.PIPE, check=True).stdout
        audio = np.frombuffer(raw, dtype=np.float32).copy()
        live = np.flatnonzero(np.abs(audio) > .0025)
        if not len(live):
            raise RuntimeError('무음 음성: ' + job['key'])
        audio = audio[max(0, live[0] - round(.035 * sr)):min(len(audio), live[-1] + round(.055 * sr))]
        audio *= min(3.5, .12 / max(.001, float(np.sqrt(np.mean(audio * audio)))), .86 / max(.01, float(np.max(np.abs(audio)))))
        np.save(root / '.production' / (job['key'] + '_pcm_01.npy'), audio)
        durations.append({'key': job['key'], 'scene': job['scene'], 'line': job['unit']['line'], 'seconds': len(audio) / sr})
    (root / '.production/audio_durations_01.json').write_text(json.dumps(durations, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 음성 길이 확인하는 단계 :: ', len(durations), sum(x['seconds'] for x in durations if x['line'] < 200), sum(x['seconds'] for x in durations), flush=True)

if stage == 'select':
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    durations = json.loads((root / '.production/audio_durations_01.json').read_text(encoding='utf-8'))
    dmap = {(d['scene'], d['line']): d for d in durations}
    targets = [50, 75, 75, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 105]
    pieces = [np.zeros(round(.16 * sr), dtype=np.float32)]
    cursor = .16
    captions = []
    selected = []
    for scene in p['scenes']:
        sid = scene['id']
        gap = .09 if sid in [6, 12, 15] else .12
        originals = [u for u in scene['units'] if u['line'] < 200]
        extras = [u for u in scene['units'] if u['line'] >= 200]
        base_length = sum(dmap[(sid, u['line'])]['seconds'] + gap for u in originals)
        choices = []
        for flags in itertools.product([False, True], repeat=len(extras)):
            extra_length = sum(dmap[(sid, u['line'])]['seconds'] + gap for u, flag in zip(extras, flags) if flag)
            choices.append((abs(base_length + extra_length - targets[sid - 1]), flags))
        flags = min(choices)[1]
        keys = {u['line'] for u, flag in zip(extras, flags) if flag}
        selected.extend((sid, line) for line in keys)
        scene['units'] = [u for u in scene['units'] if u['line'] < 200 or u['line'] in keys]
        scene['start'] = cursor
        for unit in scene['units']:
            key = dmap[(sid, unit['line'])]['key']
            audio = np.load(root / '.production' / (key + '_pcm_01.npy'))
            end = cursor + len(audio) / sr
            captions.append({'scene': sid, 'line': unit['line'], 'start': cursor, 'end': end, 'text': unit['text'], 'speaker': unit.get('speaker', 'NARRATOR'), 'origin': unit['origin']})
            pieces.extend([audio, np.zeros(round(gap * sr), dtype=np.float32)])
            cursor = end + gap
        scene['end'] = cursor
        pieces.append(np.zeros(round(.10 * sr), dtype=np.float32))
        cursor += .10
    p['body_end'] = round(cursor * 30) / 30
    p['duration_seconds'] = p['body_end'] + 15
    p['selected_supplemental_units'] = len(selected)
    voice = np.concatenate(pieces)
    full = np.zeros(round(p['duration_seconds'] * sr), dtype=np.float32)
    full[:min(len(full), len(voice))] = voice[:len(full)]
    with wave.open(str(root / 'audio/narration_01.wav'), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sr)
        output.writeframes((np.clip(full, -.98, .98) * 32767).astype(np.int16).tobytes())
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / '.production/captions_01.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / 'narration_script_01.txt').write_text('\n\n'.join('SCENE %02d · %s\n\n%s' % (s['id'], s['title'], '\n\n'.join(('드라큘라: ' if u.get('speaker') else '') + u['text'] for u in s['units'])) for s in p['scenes']), encoding='utf-8')
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(root / 'audio/narration_01.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', str(root / 'exports/narration_01.mp3')], check=True)
    print('FIELD FILES 6화 최종 나레이션 배치하는 단계 :: ', p['duration_seconds'], len(captions), len(selected), [(s['id'], round(s['end'] - s['start'], 2)) for s in p['scenes']], flush=True)

if stage == 'register':
    name, generated = sys.argv[2:4]
    plans = []
    for filename in ['master_plan_01.json', 'photo_plan_01.json']:
        path = root / 'prompts' / filename
        if path.exists():
            plans.extend(json.loads(path.read_text(encoding='utf-8'))['images'])
    item = next(x for x in plans if x['name'] == name)
    target = root / item['image']
    shutil.copy2(generated, target)
    manifest_path = root / 'prompts/generation_manifest_01.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {'tool': 'built-in image_gen', 'episode': '06', 'images': []}
    manifest['images'] = [x for x in manifest['images'] if x['name'] != name]
    manifest['images'].append({'name': name, 'image': item['image'], 'prompt': item['prompt'], 'references': item.get('references', []), 'generated_path': generated, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    if item.get('permanent_copy'):
        fixed = base / item['permanent_copy']
        fixed.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, fixed)
    print('FIELD FILES 6화 생성 이미지 보관하는 단계 :: ', name, target, flush=True)
