import hashlib
import json
import re
import sys
from pathlib import Path

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/video/scp_1983_ep11'
source=Path(sys.argv[1]).read_bytes()
original=source.decode('utf-8-sig').replace('\r\n','\n')
for name in ('','audio','images','references','prompts','clips','exports','.production'):
    (root/name).mkdir(parents=True,exist_ok=True)
(root/'source_script_01.txt').write_bytes(source)
headings=list(re.finditer(r'^SCENE (\d+)\. (.+)\.$',original,re.M))
scenes=[]
shots=[]
cut_boundaries={1:[5,7],2:[1,2,3],3:[2,3,5],4:[1,2,4],5:[2,7,11],6:[2,6,8],7:[2,6,9],8:[2,6,10],9:[3,7,9],10:[2,5,8],11:[2,4,13],12:[3,4,7],13:[2,4,5],14:[3,7,11],15:[1,3]}
style='''Use case: photorealistic-natural. Asset type: ONE production still for a serious live-action mystery horror film. FULL BLEED LANDSCAPE 16:9, 1920x1080 target. Create ONE single coherent photograph, never a contact sheet, collage, storyboard, split screen or montage. Real camera optics, fine natural grain, believable practical lighting, real muted COLOR. No text, labels, episode title, subtitles, logos, warning graphics, readable phone text or watermarks. Keep all important faces, hands and props inside x6%..94%, y8%..81%; bottom14% should be unobtrusive environment for later subtitles. When standing, walking, kneeling or sitting are shown, include anatomically connected hips, BOTH legs and BOTH feet and shoes, fully inside the frame with space around them. A specifically requested hand, eye or face insert may intentionally exclude the lower body. Natural desk/chair/body occlusion and steering-wheel/hand contact. No deformed hands, fused limbs, amputations or extra fingers. Only people and entities explicitly described appear. NO ghost faces in sky, windows, reflections or smoke. No visual warping, monster buildings or giant supernatural faces. Complex action is a single BEFORE or AFTER state, no motion trail or multiple poses. Characters do not speak or lip-sync.'''
daniel='''DANIEL: same ordinary white adult male aged about36, short dark brown hair, grey-hazel eyes, angular face, short neat brown beard, solid working mechanic build. Navy mechanic coveralls over a plain grey T-shirt, black work boots, simple silver wedding band on LEFT ring finger. Preserve exact face, haircut, beard and build from Daniel references; do not replace him with the investigator. He has no wounds, blood or bandages in the early memory. After the broken glass incident he has a SMALL hand injury and modest blood transfer on palms and navy sleeves. In the CURRENT interview both hands are naturally wrapped in clean medical bandages, sleeves retain small dried blood stains.'''
wife='''WIFE: same adult white woman aged about34, shoulder-length dark blonde hair, brown eyes, soft natural face; cream blouse, light brown cardigan, dark blue jeans, simple silver wedding ring on LEFT ring finger, sensible dark shoes. Preserve exact wife reference face. She is an ordinary person, not a ghost. When first found on the floor her chest and clothes are entirely intact, NO wound, NO blood. Only after Daniel attempts first aid can a SMALL amount of blood from HIS hands transfer to her clothing.'''
investigator='''INVESTIGATOR: same white middle-aged man around50, short tidy hair with grey at temples, clean shaven, charcoal jacket over dark shirt, restrained expression. Appears ONLY in the present interview room. No uniform or rank label. Match exact investigator reference face.'''
entity='''BLACK ENTITY: ordinary human height, a perfectly matte black solid HUMAN silhouette, distinguishable head, torso, two arms and two legs. Surface stays flat black even under headlamps. NO eyes, glowing dots, mouth, teeth, horns, armour, clothing folds, smoke, tentacles or skin detail. Multiple entities look nearly identical. The carried heart is a SMALL indistinct dull red oval held at hand level, shown from a respectful distance, NO anatomical texture, vessels, exposed tissue or gore; do not add a human chest wound.'''
farm='''FARM: fixed ordinary abandoned ONE STOREY wooden farmhouse at the edge of a rural field, faded grey timber siding, old roof, partly collapsed front porch steps. FRONT door opens into a perfectly unlit black space that reflects no light. Back door and windows show normal old rooms. Kitchen has faded green tiles and an old wooden cupboard, preserve these when rooms connect incorrectly. No bending architecture. Vehicles: one plain WHITE tow truck with dark cab interior; original recovered passenger car is DARK GREEN; the later customer's car is a SILVER GREY hatchback. Never interchange the vehicles.'''
for i,h in enumerate(headings):
    sid=int(h.group(1))
    block=original[h.end():headings[i+1].start() if i+1<len(headings) else original.index('별도 제작 자료.')]
    if sid==16:
        continue
    pictures,narration=block.split('\n나레이션.\n',1)
    narration=re.split(r'\n(?:음성 전환 지시|음향과 호흡 지시|음향과 전환 지시|마지막 연출 지시)\.',narration)[0]
    visible=' '.join(narration.split())
    sentences=re.split(r'(?<=[.!?])\s+',visible)
    assert len(sentences)>0
    assert all(text.endswith('다.') for text in sentences)
    sentences=[text[:-2]+'습니다.' for text in sentences]
    if sid==2:
        sentences[-1]='최면 속에서 드러난 그의 기억은, 다음과 같았습니다.'
    voice='A'
    time=re.search(r'(\d\d):(\d\d)–(\d\d):(\d\d)',pictures)
    start=int(time[1])*60+int(time[2])
    end=int(time[3])*60+int(time[4])
    scenes.append({'id':sid,'title':h.group(2),'voice':voice,'requested_start':start,'requested_end':end,
                   'sentences':[{'text':text,'spoken':text} for text in sentences]})
    descriptions=re.findall(r'^\d+\. (.+)$',pictures,re.M)
    assert len(descriptions)==(3 if sid in (1,15) else 4)
    for c,description in enumerate(descriptions,1):
        shot_id=len(shots)+1
        source_description=description
        if sid==1 and c==1:
            description='농가와 사건 단서를 먼저 보여주는 도입. 새벽 직전의 들판 끝에 같은 낡은 단층 회색 농가가 있다. 열린 현관 안은 검고, 길가에는 흰색 견인차와 멀리 경찰 차량 불빛이 작게 남아 있다. 조사실, 조사관, 시신, 검은 형체는 보이지 않는다. 풍경과 사건의 흔적만 담는다.'
        elif sid==1 and c==3:
            description='조사실 대신 기억의 핵심 단서를 보여준다. 같은 농가의 무너진 현관 계단과 열린 문을 가까운 사선 구도로 담는다. 빛바랜 회색 목재는 분명히 보이지만 문 안쪽은 빛을 전혀 반사하지 않는 검은 면이다. 형체, 사람, 보고서, 사진 테두리, 글자는 없다.'
        state=('CURRENT INTERVIEW: cold blue-grey fluorescent lighting, bandaged hands and slightly dried blood on sleeves. '
               if sid in (1,15) or sid==2 and c<4 else
               'EARLY MEMORY: normal warm natural daylight, Daniel has CLEAN uninjured hands with only light mechanical grease, NO bandages or blood. '
               if sid in (3,4,5,6) or sid==2 else
               'MEMORY: increasingly desaturated cool natural colour, NO bandages and NO blood on Daniel or wife before scene11 cut4. '
               if sid<11 else
               'MEMORY: dim cool desaturated ordinary evening light, Daniel hands and sleeves modestly bloodied ONLY after glass injury, NO bandages, no exposed wound closeup. ')
        if sid==11 and c<4:
            state='MEMORY: dim evening. Daniel hands and sleeves have NO blood, NO bandages yet. Wife fully clothed and intact, NO blood or chest injury. '
        elif sid==11 and c==4:
            state='MEMORY after glass collision. Daniel has small hand blood marks, no visible open wound or embedded glass closeup. Wife clothes and chest still intact and blood-free. '
        if sid in (3,4,5):
            light='Warm late afternoon sunlight, an ordinary everyday world, no unnatural fog.'
        elif sid in (6,7):
            light='Slightly cooler muted late daylight and apprehensive natural shadows.'
        elif 8<=sid<=14:
            light='Low saturation nighttime or dusk practical light as specified, faces still readable. Maintain realistic colour, never monochrome noir.'
        else:
            light='Cold restrained blue-grey contemporary interview room.'
        refs=[]
        if shot_id not in (2,12):
            if sid in (1,2,15): refs=[2]
            elif sid in (3,9,10,11,12): refs=[10] if shot_id!=10 else [2]
            else: refs=[10,12]
        if sid in (4,5,6,13,14) and shot_id not in (12,21):
            refs=list(dict.fromkeys(refs+[12]))
        if sid in (8,11,12,13,14) and shot_id not in (21,):
            refs=list(dict.fromkeys(refs+[21]))
        prompt=style+'\n'+daniel+'\n'+wife+'\n'+investigator+'\n'+entity+'\n'+farm+'\nCONTINUITY STATE: '+state+'\nLIGHTING: '+light+'\nEXACT SHOT TO CREATE: '+description+'\nFreeze one clear state from the description. Camera movement and all sound are added later; do not illustrate audio as symbols. Do not add any character not explicitly in this particular shot. Reference images may contain other characters: copy only the character, farmhouse or vehicle relevant to this shot.'
        shots.append({'id':shot_id,'scene':sid,'cut':c,'voice':voice,'description':description,'source_description':source_description,
                      'image':f'images/scene_{sid:02d}_cut_{c:02d}_01.png','clip':f'clips/shot_{shot_id:02d}_02.mp4',
                      'reference_shots':refs,'prompt':prompt})
assert len(scenes)==15 and len(shots)==58
project={'episode':11,'series':'SCP: FIELD FILES','scp_number':'1983','title':original.splitlines()[0],
         'subtitle':'최면 속의 목격자','width':1920,'height':1080,'fps':30,'requested_duration_seconds':900,
         'voices':{'A':{'name':'ko-KR-HyunsuMultilingualNeural','rate':'+10%','pitch':'-16Hz','direction':'전체를 처음의 중후한 남성 음색 하나로 통일한 차분한 제3자 존댓말 해설'}},
         'voice':{'A':'ko-KR-HyunsuMultilingualNeural','rate':'+10%'},
         'audio_revision':'02','narration_style':'전체 하십시오체 존댓말, 단일 제3자 나레이터',
         'sentence_gap_seconds':.60,'comma_gap_seconds':.32,'closing_picture_seconds':6,'ending_seconds':15,
         'duration_policy':'실제 +10% 문장별 존댓말 낭독을 우선하며 목표 시간을 맞추기 위한 음성 감속·무음 추가·내용 생략을 하지 않습니다.',
         'scenes':scenes,'shots':shots,'cut_boundaries':cut_boundaries,'source_sha256':hashlib.sha256(source).hexdigest(),
         'encoding':{'mode':'H.264 VBR 2-Pass','video_kbps':6000,'audio_kbps':192},
         'exports':{'video':'scp_field_files_ep11_scp1983_02.mp4','thumbnail':'thumbnail_field_files_ep11_scp1983_02.png',
                    'narration':'narration_02.mp3','audio_mix':'audio_mix_02.mp3','subtitles':'subtitles_02.srt'}}
(root/'project_01.json').write_text(json.dumps(project,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_script_01.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in scenes)+'\n',encoding='utf-8')
(root/'narration_delivery_01.txt').write_text('\n\n'.join(f'SCENE {scene["id"]:02d} · VOICE {scene["voice"]}\n'+'\n'.join(s['spoken'] for s in scene['sentences']) for scene in scenes)+'\n',encoding='utf-8')
(root/'prompts/image_prompts_01.json').write_text(json.dumps(shots,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'prompts/thumbnail_prompt_01.txt').write_text(original.split('썸네일 제작 프롬프트.\n',1)[1],encoding='utf-8')
(root/'prompts/ending_prompt_01.txt').write_text(original.split('엔딩 화면 생성 프롬프트.\n',1)[1].split('별도 제작 자료.')[0],encoding='utf-8')
print('FIELD FILES 11화 원문과 58개 컷을 준비하는 단계 :: ',len(shots),sum(len(s['sentences']) for s in scenes),flush=True)
