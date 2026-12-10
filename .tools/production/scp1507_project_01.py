import hashlib
import json
import shutil
from pathlib import Path

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_1507'
for folder in ('audio','references','images','clips','exports','prompts/image_records','.production'):
    (root/folder).mkdir(parents=True,exist_ok=True)
source='''SCP 기밀 다큐멘터리 | SCP-1507 플라스틱 홍학
부제: 그에게만 온순했던 장식들

예상 길이 55~65초
총 3장면 · 장면당 2컷
중후한 남성 나레이터 한 명 · 차분하고 절제된 낭독
화면 자막은 아래 나레이션에서 문장부호를 제외하고 의미 단위로 표시합니다

SCENE 01 · 친구를 죽인 선물
화면 ①
비 내리는 주택 정원에 분홍색 플라스틱 홍학들이 서 있습니다
카메라 가까이에 놓인 홍학 한 마리의 부리가 유난히 날카롭게 보입니다
화면 ②
정원에 들어선 남자를 향해 홍학들이 일제히 고개를 돌립니다
곁에 서 있는 리로이에게는 아무런 적대감도 보이지 않습니다
나레이션
친구가 준 선물이, 그 친구를 죽였습니다.
SCP-1507은, 살아 있는 새처럼 움직이는 서른 개의 플라스틱 홍학입니다.
낯선 사람을 공격하지만, 리로이 데이라는 남자에게만은 온순합니다.

SCENE 02 · 외로운 남자의 정원
화면 ①
사건 이전의 낮
친구 마크가 집에 찾아와 리로이에게 작은 홍학 장식을 건넵니다
화면 ②
시간이 흐른 뒤 같은 정원
홍학의 수가 늘어났고 리로이는 움직이는 홍학들 사이에 앉아 있습니다
인공적인 플라스틱 몸체와 가느다란 지지대 형태를 유지합니다
나레이션
청력을 잃은 리로이에게, 친구 마크가 홍학 장식을 선물했습니다.
정원에는 홍학들이 늘어났고, 리로이는 그것들을 살아 있는 새로 대했습니다.
하지만 마크는, 그저 플라스틱 장식이라고 생각했습니다.

SCENE 03 · 진짜 친구가 사라진 자리
화면 ①
밤의 정원으로 돌아옵니다
쓰러진 마크 곁에서 리로이가 필사적으로 심폐소생술을 하고 있습니다
찢어진 옷과 주변의 홍학들로 공격의 흔적을 표현하며 상처는 확대하지 않습니다
화면 ②
재단이 확보한 정원 형태의 격리 공간
리로이가 들어오자 경계하던 홍학들이 조용히 그의 주변으로 모여듭니다
나레이션
리로이가 홍학을 보여주겠다며 마크를 데려온 날, 개체들이 그를 공격했습니다.
요원이 도착했을 때, 리로이는 찔린 상처투성이인 친구를 살리려 애쓰고 있었습니다.
마크는 끝내 살아나지 못했습니다.
재단은 리로이에게 현실 조작 능력이 있다고 의심했습니다.
그의 기억을 지운 뒤에도, 홍학들은 여전히 그에게만 온순했습니다.

고정 엔딩 · 약 4초
검은 배경에 흰색 SCP 재단 로고를 표시합니다
유클리드 등급만 황색으로 표시합니다
SCP-1507
OBJECT CLASS: EUCLID
SECURE. CONTAIN. PROTECT.
확보. 격리. 보호.

썸네일
전경의 거대한 플라스틱 홍학 부리와 뒤편에 쓰러진 남자를 대각선 구도로 배치합니다
리로이는 홍학들 사이에 홀로 무사히 서 있습니다
SCP 기밀 다큐멘터리
SCP-1507 플라스틱 홍학
친구가 준 선물의 정체
'''
(root/'source_script_01.txt').write_text(source,encoding='utf-8')
sentences=[
    (1,1,'친구가 준 선물이, 그 친구를 죽였습니다.'),
    (1,1,'SCP-1507은, 살아 있는 새처럼 움직이는 서른 개의 플라스틱 홍학입니다.'),
    (1,2,'낯선 사람을 공격하지만, 리로이 데이라는 남자에게만은 온순합니다.'),
    (2,3,'청력을 잃은 리로이에게, 친구 마크가 홍학 장식을 선물했습니다.'),
    (2,4,'정원에는 홍학들이 늘어났고, 리로이는 그것들을 살아 있는 새로 대했습니다.'),
    (2,4,'하지만 마크는, 그저 플라스틱 장식이라고 생각했습니다.'),
    (3,5,'리로이가 홍학을 보여주겠다며 마크를 데려온 날, 개체들이 그를 공격했습니다.'),
    (3,5,'요원이 도착했을 때, 리로이는 여러 곳을 찔린 친구에게 심폐소생술을 하고 있었습니다.'),
    (3,5,'마크는 끝내 살아나지 못했습니다.'),
    (3,6,'재단은 리로이에게 현실 조작 능력이 있다고 의심했습니다.'),
    (3,6,'그의 기억을 지운 뒤에도, 홍학들은 여전히 그에게만 온순했습니다.'),
]
utterances=[{'id':i,'scene':s,'shot':c,'voice':'narrator','text':t,'spoken':t.replace('SCP-1507','에스씨피 일오공칠'),'take':f'audio/utterance_{i:02d}_01.wav'} for i,(s,c,t) in enumerate(sentences,1)]
voices=json.loads((base/'scp_document/shorts/scp_662/project_01.json').read_text(encoding='utf-8'))['voices']
p={'episode':None,'scp_number':'1507','title':'SCP 기밀 다큐멘터리 | SCP-1507 플라스틱 홍학','subtitle':'그에게만 온순했던 장식들',
   'width':1080,'height':1920,'fps':30,'safe_area':{'left':100,'right':880,'top':300,'bottom':1220},
   'requested_duration_seconds':60,'ending_seconds':4,'engine':'Qwen3-TTS','voices':{'narrator':voices['narrator']},
   'utterances':utterances,'scenes':[{'id':1,'title':'친구를 죽인 선물'},{'id':2,'title':'외로운 남자의 정원'},{'id':3,'title':'진짜 친구가 사라진 자리'}],
   'shots':[{'id':i,'scene':(i+1)//2,'cut':(i-1)%2+1,'image':f'images/shot_{i:02d}_01.png','clip':f'clips/shot_{i:02d}_01.mp4'} for i in range(1,7)],
   'exports':{'video':'scp1507_shorts_01.mp4','thumbnail':'thumbnail_scp1507_01.png'},
   'audio_speed_processing':1.0,'duration_policy':'기존 Qwen3 기준 음색을 유지하고 실제 문장별 녹음 길이에 맞춰 약 1분으로 편집합니다. 분량을 맞추기 위한 속도 변경이나 무음 추가는 하지 않습니다.',
   'narration_edits':[{'before':'리로이는 찔린 상처투성이인 친구를 살리려 애쓰고 있었습니다.','after':'리로이는 여러 곳을 찔린 친구에게 심폐소생술을 하고 있었습니다.','reason':'어색한 수식을 정리하고 제공 원문의 심폐소생술 행동과 찔린 상처를 명확히 연결합니다.'}],
   'source_attribution':{'title':'SCP-1507','author':'Anonymous (original); Rex Atlas (2021 rewrite)','url':'https://scp-wiki.wikidot.com/scp-1507','metadata_url':'https://scp-wiki.wikidot.com/attribution-metadata','license':'CC BY-SA 3.0'},
   'source_sha256':hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest()}
p['shots'][1]['image']='images/shot_02_02.png'
p['shots'][2]['image']='images/shot_03_02.png'
p['shots'][4]['image']='images/shot_05_02.png'
(root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_script_01.txt').write_text('\n\n'.join(u['text'] for u in utterances)+'\n',encoding='utf-8')
for ext in ('wav','txt','json'):
    shutil.copy2(base/f'scp_document/shorts/scp_662/references/voice_narrator_01.{ext}',root/f'references/voice_narrator_01.{ext}')
shutil.copy2(base/'.tools/production/field_files/common_01/scp_logo_01.png',root/'references/scp_logo_01.png')
(root/'prompts/character_plan_01.json').write_text(json.dumps({
    'Leroy_Day':'44세 백인 남성 약간 통통한 체격 짧고 약간 후퇴한 짙은 갈색 머리 짧은 수염 남색 니트 카디건 밝은 회색 티셔츠 짙은 회색 바지 갈색 작업화',
    'Mark_Farman':'42세 백인 남성 리로이보다 약간 크고 마른 체격 짧은 모래빛 금발 깨끗이 면도한 얼굴 올리브색 필드 재킷 크림색 헨리 셔츠 파란 청바지 갈색 구두',
    'SCP1507':'분홍색 블로몰드 플라스틱 정원 홍학 장식 검은 부리 끝 칠한 작은 눈 성형 이음매 두 개의 가는 금속 막대 다리 깃털과 살 생물형 다리 없음',
    'location':'낡지만 잘 관리된 흰색 목조 주택 흰색 현관 울타리 작은 잉어 연못 습한 플로리다 교외 정원',
    'appearance_note':'원작에 명시되지 않은 얼굴과 의상은 이 영상의 재연을 위한 고정 설정입니다.'
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('SCP1507 제작 입력을 준비하는 단계 :: ',len(utterances),sum(len(u['text']) for u in utterances),flush=True)
