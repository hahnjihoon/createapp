import hashlib
import json
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_662'
for folder in ('audio', 'images', 'references', 'prompts', 'clips', 'exports', '.production'):
    (root / folder).mkdir(parents=True, exist_ok=True)

segments = [
    (1,1,'narrator','SCP-662는, 작은 은제 호출벨처럼 보이는 변칙 개체입니다.'),
    (1,1,'narrator','크기는 작고, 구조도 단순합니다.'),
    (1,2,'narrator','하지만 이 벨을 울리는 순간, 재단은 늘 같은 인물을 마주하게 됩니다.'),
    (1,2,'narrator','그는 자신을, 집사라고 소개합니다.'),
    (2,3,'narrator','벨을 울리면, 미스터 디즈라 불리는 집사가 나타납니다.'),
    (2,4,'deeds','부르셨습니까, 손님?'),
    (2,4,'agent','커피 한 잔을 가져와.'),
    (2,4,'deeds','준비되었습니다.'),
    (2,4,'narrator','그는 요청을 이해하고, 수행 가능한 일이라면 거의 즉시 처리합니다.'),
    (2,4,'narrator','음식, 문서, 소형 물품.'),
    (2,4,'narrator','대부분의 간단한 요구는, 짧은 시간 안에 현실이 됩니다.'),
    (3,5,'agent','그렇다면, 핵탄두를 가져올 수 있나?'),
    (3,6,'deeds','죄송합니다만, 그 요청은 수행할 수 없습니다.'),
    (3,6,'narrator','SCP-662의 가장 중요한 특징은, 무한한 능력이 아니라, 선택적인 수행 능력입니다.'),
    (3,6,'narrator','그 능력의 원리는, 아직 밝혀지지 않았습니다.'),
    (3,6,'narrator','다만 가능한 것은 가져오고, 불가능한 것은 정중히 거절합니다.'),
    (3,6,'narrator','작고 조용한 벨 하나.'),
    (3,6,'narrator','그러나 그 안에는, 아직 설명되지 않은 질서가 숨어 있습니다.'),
]
utterances = []
for number,(scene,shot,voice,text) in enumerate(segments,1):
    spoken = text.replace('SCP-662','에스씨피 육육이')
    utterances.append({'id':number,'scene':scene,'shot':shot,'voice':voice,'text':text,'spoken':spoken,'take':f'audio/utterance_{number:02d}_01.wav'})

voices = {
    'narrator':{
        'label':'나레이터','seed':71,
        'reference_text':'이 벨의 작동 원리는 아직 밝혀지지 않았습니다. 기록된 현상을 차분히 살펴보겠습니다.',
        'description':'A native Korean man around sixty-five years old with an audibly mature ordinary low baritone voice, a little natural age-related grain, steady breath and clear Korean pronunciation. A senior researcher giving a quiet, matter-of-fact explanation to an adult listener. Measured unhurried pace, smooth connected phrasing and short breaths. Restrained natural pitch movement and even volume. Finish polite Korean sentences clearly and plainly. No theatrical storytelling, suspenseful stress, announcer delivery, artificial growl or exaggerated bass. One consistent older male speaker.'},
    'agent':{
        'label':'요원','seed':103,
        'reference_text':'커피 한 잔을 가져와. 그렇다면, 핵탄두를 가져올 수 있나?',
        'description':'A native Korean-speaking adult man in his late thirties with a clear medium-pitched male voice, dry and direct, lightly forward nasal resonance, distinct from an older bass narrator. Quiet everyday requests and a calm curious question, short and matter-of-fact, not orders shouted at someone. Natural conversational pace, little emotional emphasis, no stage acting, no dramatic pitch rises, no aggression, no whispering. Same male speaker throughout.'},
    'deeds':{
        'label':'집사','seed':147,
        'reference_text':'부르셨습니까, 손님? 준비되었습니다. 죄송합니다만, 그 요청은 수행할 수 없습니다.',
        'description':'A courteous mature man around fifty-five speaking fluent native Korean, with a smooth light mid-baritone voice, rounded gentle resonance and careful crisp diction. A discreet professional butler speaking to one guest at close distance. Soft-spoken, composed, modest and politely formal, gentle restrained warmth. Plain short statements and a quiet courteous refusal, without smiling theatrically or performing an English accent. His pitch and resonance are clearly lighter and smoother than an elderly low narrator and less dry than a younger field agent. No exaggerated bowing voice, singing cadence, booming bass, breathy seduction or dramatic acting. One consistent male speaker.'},
}
scene_titles = {1:'벨의 정체',2:'호출',3:'한계와 불안함'}
project = {
    'episode':'20.5','scp_number':'662','title':'EP20.5 SCP 기밀 다큐멘터리 | SCP-662 집사의 호출벨',
    'subtitle':'벨을 울리면, 누군가가 온다','width':1080,'height':1920,'fps':30,
    'safe_area':{'left':100,'right':880,'top':300,'bottom':1220},
    'requested_duration_seconds':60,'ending_seconds':5,
    'dialogue_explicitly_authorized':True,'engine':'Qwen3-TTS','voices':voices,'utterances':utterances,
    'scenes':[{'id':i,'title':scene_titles[i]} for i in (1,2,3)],
    'shots':[{'id':i,'scene':(i+1)//2,'cut':1 if i%2 else 2,'image':f'images/shot_{i:02d}_01.png','clip':f'clips/shot_{i:02d}_01.mp4'} for i in range(1,7)],
    'exports':{'video':'ep20_5_scp662_01.mp4','thumbnail':'thumbnail_ep20_5_scp662_01.png'},
    'audio_speed_processing':1.0,
    'duration_policy':'차분한 Qwen3 원음과 원문의 핵심 내용을 우선하며, 약 1분 목표를 맞추기 위해 발화를 가속하거나 내용을 임의로 생략하지 않습니다.',
    'narration_edits':[
        {'before':'평범한 은색 탁상벨','after':'작은 은제 호출벨','reason':'원설정의 작은 손잡이형 은제 벨과 일치시킵니다.'},
        {'before':'그는 무엇이 가능한지 설명하지 않습니다.','after':'그 능력의 원리는, 아직 밝혀지지 않았습니다.','reason':'불가능한 요청을 설명하거나 정중히 거절한다는 설정과 모순되지 않게 합니다.'},
    ],
    'source_attribution':{'title':'SCP-662','author':'Rick Revelry','url':'https://scp-wiki.wikidot.com/scp-662','license':'CC BY-SA 3.0'},
}
source_path = root / 'source_script_01.txt'
if source_path.exists():
    project['source_sha256'] = hashlib.sha256(source_path.read_bytes()).hexdigest()
(root/'project_01.json').write_text(json.dumps(project,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_delivery_01.txt').write_text('\n\n'.join(f'SCENE {u["scene"]:02d} · {voices[u["voice"]]["label"]}\n{u["spoken"]}' for u in utterances)+'\n',encoding='utf-8')
(root/'prompts/voice_profiles_01.json').write_text(json.dumps(voices,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('EP20.5 대본과 세 목소리를 준비하는 단계 :: ',len(utterances),len(project['shots']),root,flush=True)
