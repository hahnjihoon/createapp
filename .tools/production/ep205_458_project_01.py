import hashlib
import json
import shutil
from pathlib import Path

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_458_ep20_5'
for folder in ('audio','references','images','clips','exports','prompts/image_records','.production'):
    (root/folder).mkdir(parents=True,exist_ok=True)
sentences=[
    (1,1,'narrator','이 피자 상자는, 주문을 받지 않습니다.'),
    (1,1,'narrator','손으로 상자를 잡으면, 안에 갓 구운 피자가 생깁니다.'),
    (1,2,'agent','그럼, 페퍼로니로 부탁합니다.'),
    (1,2,'researcher','주문 대신, 상자를 직접 잡아 보세요.'),
    (2,3,'narrator','상자를 잡자, 막 구운 피자가 나타났습니다.'),
    (2,3,'agent','잠깐만요, 파인애플이네요?'),
    (2,3,'researcher','지금 주문한 것과, 좋아하는 건 다른가 보네요.'),
    (2,4,'agent','어릴 때 동생이랑, 늘 이걸 먹었는데요.'),
    (2,4,'researcher','이번엔 제가 잡아 볼게요.'),
    (3,5,'narrator','연구원이 잡자, 같은 상자에 전혀 다른 피자가 생겼습니다.'),
    (3,5,'researcher','제가 좋아하는 버섯 피자가 나왔네요.'),
    (3,6,'narrator','SCP-458은, 무의식 속 취향에 맞춰 피자를 끝없이 만들어냅니다.'),
    (3,6,'narrator','재단은 이 상자를, 직원 식당에 두었습니다.'),
    (3,6,'narrator','위험한 하루를 보낸 직원들에게, 따뜻한 한 끼를 건네기 위해서였습니다.'),
]
voices=json.loads((base/'scp_document/shorts/scp_662/project_01.json').read_text(encoding='utf-8'))['voices']
voices={role:voices[role] for role in ('narrator','agent')}
voices['researcher']={
    'label':'연구원','seed':45821,
    'reference_text':'주문 대신, 상자를 직접 잡아 보세요. 지금 주문한 것과, 좋아하는 건 다른가 보네요. 이번엔 제가 잡아 볼게요.',
    'description':'A native Korean woman around forty years old, unmistakably female, with a clear comfortable mid-range speaking voice, gently warm chest resonance and mature ordinary diction. A researcher casually talking to a colleague across a small table in a quiet cafeteria. Natural everyday conversation, connected Korean phrases with small breaths, relaxed and quietly observant. Keep a steady modest volume and restrained normal pitch movement. No narration cadence, formal announcer rhythm, customer-service cheer, breathy whisper, high childish voice, seductive tone or exaggerated surprise. No performed character accent or comic delivery. Clean close recording without audible reverb or background sound. One consistent adult female speaker.'
}
utterances=[{'id':i,'scene':s,'shot':c,'voice':v,'text':t,'spoken':t.replace('SCP-458','에스씨피 사오팔'),'take':f'audio/utterance_{i:02d}_01.wav'} for i,(s,c,v,t) in enumerate(sentences,1)]
shots=[
    {'id':1,'scene':1,'cut':1,'title':'닫힌 상자','visual':'야간 직원 식당의 나무 테이블 위 작은 주황색 피자 상자 전체 클로즈업 인물 없음'},
    {'id':2,'scene':1,'cut':2,'title':'말로 한 주문','visual':'남성 요원과 여성 연구원이 테이블 양옆에 서 있음 상자는 닫힌 상태 손을 대기 전 자연스러운 대화'},
    {'id':3,'scene':2,'cut':1,'title':'예상 밖의 취향','visual':'남성 요원의 맨손이 잡은 열린 상자 안에 파인애플과 햄이 올라간 피자가 있음'},
    {'id':4,'scene':2,'cut':2,'title':'남아 있던 취향','visual':'남성 요원은 첫 피자를 흰 접시에 옮겨 들고 있음 테이블 위 상자는 다시 닫혀 있고 여성 연구원이 손을 뻗음'},
    {'id':5,'scene':3,'cut':1,'title':'다른 사람이 잡은 상자','visual':'같은 상자를 잡은 흰 가운 소매의 여성 손 열린 상자 안 버섯 피자 첫 파인애플 피자는 상자 밖 흰 접시에 따로 있음'},
    {'id':6,'scene':3,'cut':2,'title':'직원 식당의 변칙','visual':'따뜻한 직원 식당에서 두 사람이 각자 좋아하는 피자를 앞에 두고 차분히 쉬는 전신 구도 상자는 한 개만 있음'},
]
for shot in shots:
    shot.update(image=f'images/shot_{shot["id"]:02d}_01.png',clip=f'clips/shot_{shot["id"]:02d}_01.mp4')
shots[3]['image']='images/shot_04_02.png'
p={'episode':'20.5','episode_kind':'부록','scp_number':'458','english_title':'The Never-Ending Pizza Box','korean_title':'끝없는 피자 상자',
   'title':'EP20.5 SCP 기밀 다큐멘터리 | SCP-458 The Never-Ending Pizza Box 끝없는 피자 상자',
   'subtitle':'주문보다 솔직한 상자','width':1080,'height':1920,'fps':30,
   'safe_area':{'left':100,'right':880,'top':300,'bottom':1220},'requested_duration_seconds':60,'ending_seconds':4,
   'dialogue_explicitly_authorized':True,'engine':'Qwen3-TTS','voices':voices,'utterances':utterances,
   'scenes':[{'id':1,'title':'주문을 받지 않는 상자'},{'id':2,'title':'예상 밖의 취향'},{'id':3,'title':'따뜻한 한 끼'}],
   'shots':shots,'exports':{'video':'ep20_5_scp458_01.mp4','thumbnail':'thumbnail_ep20_5_scp458_01.png'},
   'audio_speed_processing':1.0,'duration_policy':'1분 전후를 목표로 자연스러운 원음 길이에 맞춰 편집하며 분량을 맞추기 위한 가속 감속이나 무음 추가는 하지 않습니다.',
   'voice_policy':'기존 남성 나레이터와 남성 요원 기준 음색을 재사용하고 여성 연구원 기준 음색을 별도로 설계합니다. 화자별 고정 복제와 문장별 녹음, 공통 음량 및 실내 공간감을 적용합니다. 후처리 피치 변경은 하지 않습니다.',
   'source_attribution':{'title':'SCP-458','author':'Palhinuk','url':'https://scp-wiki.wikidot.com/scp-458','license':'CC BY-SA 3.0'},
   'adaptation_note':'원작의 Safe 등급, 손으로 잡은 사람의 무의식적 취향에 맞는 식용 피자 생성, 직원 식당의 자유 이용 설정을 바탕으로 구성한 재연입니다. 두 직원의 얼굴 이름 대사와 페퍼로니 주문 파인애플 피자 어린 시절 회상 버섯 피자 시연은 이번 영상의 창작 실험 사례입니다.',
   'continuity':'첫 피자는 상자 밖 흰 접시로 옮긴 뒤 다른 사람이 같은 상자를 잡습니다. 피자가 공중에서 변형되거나 인물 간 순간 이동하는 효과는 사용하지 않습니다. 상자는 항상 하나입니다.'}
source=p['title']+'\n부록편\n부제: '+p['subtitle']+'\n\n1080×1920 9:16 30FPS H.264/AAC 50MB 이내\n약 1분 자연스러운 대화와 나레이션 길이 우선\n3장면 6컷\n\n'
for scene in p['scenes']:
    source+=f"SCENE {scene['id']:02d} {scene['title']}\n\n"
    for shot in shots:
        if shot['scene']==scene['id']:
            source+='화면 '+str(shot['cut'])+'\n'+shot['visual']+'\n\n'
    for u in utterances:
        if u['scene']==scene['id']:
            source+=voices[u['voice']]['label']+'\n'+u['text']+'\n\n'
source+='고정 엔딩\n흰색 SCP 로고\nSCP-458\nTHE NEVER-ENDING PIZZA BOX\nOBJECT CLASS: SAFE\nSAFE는 녹색\nSECURE. CONTAIN. PROTECT.\n확보. 격리. 보호.\n\n썸네일\nSCP 기밀 다큐멘터리\nEP20.5\nSCP-458\n끝없는 피자 상자\n주문을 듣지 않습니다\n'
(root/'source_script_01.txt').write_text(source,encoding='utf-8')
p['source_sha256']=hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest()
(root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_script_01.txt').write_text('\n\n'.join(voices[u['voice']]['label']+'\n'+u['text'] for u in utterances)+'\n',encoding='utf-8')
for role in ('narrator','agent'):
    for ext in ('wav','txt','json'):
        shutil.copy2(base/f'scp_document/shorts/scp_662/references/voice_{role}_01.{ext}',root/f'references/voice_{role}_01.{ext}')
shutil.copy2(base/'.tools/production/field_files/common_01/scp_logo_01.png',root/'references/scp_logo_01.png')
(root/'prompts/character_plan_01.json').write_text(json.dumps({
    'agent':'한국인 35세 남성 짧은 검은 머리 깨끗이 면도한 얼굴 남색 긴소매 셔츠 소매를 가볍게 접음 짙은 회색 바지 검은 구두 신분증',
    'researcher':'한국인 42세 여성 검은 머리를 낮게 묶음 차분하고 지적인 얼굴 흰 실험 가운 올리브색 블라우스 검은 바지 검은 낮은 구두 신분증',
    'box':'25.4cm 정사각형 높이 약2.54cm 주황색과 흰색 Little Caesars Hot-N-Ready 피자 상자 한 개 원작 외형을 참고한 실사 재연',
    'room':'비 오는 밤의 따뜻한 직원 식당 목재 테이블 식물 큰 유리창 간접 조명 앞치마나 취조실 없음',
    'framing':'두 인물의 전신과 양발은 화면 중앙 안전 영역에 배치 손과 피자 상자는 얼굴을 가리지 않음 클로즈업은 인물 상체나 손을 의도된 구도로 촬영'
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('EP20.5 부록 제작 입력을 준비하는 단계 :: ',len(utterances),sum(len(u['text']) for u in utterances),flush=True)
