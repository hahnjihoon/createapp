import hashlib
import json
import re
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/shorts/scp_3043'
source = (root / 'source_script_01.txt').read_text(encoding='utf-8')
aliases = {'SCP-3043':'에스씨피 삼공사삼','1937년':'천구백삼십칠 년','2005년':'이천오 년'}
punctuation = {
    '1937년에 제작된 이 타자기는, 입력된 내용에 맞춰 주변의 물리적 문서를 변경할 수 있습니다.':
        '1937년에 제작된 이 타자기는 입력된 내용에 맞춰, 주변의 물리적 문서를 변경할 수 있습니다.',
    '신원 확인 과정에서 타자기와 다시 마주한 남자는, 자신의 기록을 복구하려 했습니다.':
        '신원 확인 과정에서, 타자기와 다시 마주한 남자는 자신의 기록을 복구하려 했습니다.',
    'SCP-3043에게 인간의 기억은, 종이에 적힌 문장과 마찬가지로 수정할 수 있는 이야기였습니다.':
        'SCP-3043에게 인간의 기억은 종이에 적힌 문장과 마찬가지로, 수정할 수 있는 이야기였습니다.',
}
sections = re.split(r'^## \*\*SCENE (\d{2})\. ',source,flags=re.M)[1:]
scenes = []
for number,section in zip(sections[::2],sections[1::2]):
    speech=section.split('### **나레이션**',1)[1]
    speech=re.split(r'^## \*\*고정 엔딩',speech,flags=re.M)[0].strip()
    sentences=[]
    for sentence in (line.strip() for line in speech.splitlines() if line.strip()):
        text=punctuation.get(sentence,sentence)
        spoken=text
        for before,after in aliases.items():
            spoken=spoken.replace(before,after)
        sentences.append({'text':text,'spoken':spoken})
    scenes.append({'id':int(number),'title':section.splitlines()[0].strip('*'),'sentences':sentences,'start':0,'end':0})
assert len(scenes)==6
employee=('The SAME ordinary 32-year-old white male Foundation records clerk in every image: short neatly '
          'combed medium-brown hair, clean-shaven, blue-grey eyes, ordinary oval face, no resemblance to a '
          'fedora detective. White shirt, medium-grey modern business suit jacket and matching trousers, '
          'plain black necktie, black leather office shoes, small clipped Foundation photo ID badge. ')
machine=('SCP-3043 is ONE authentic black 1937 Olympia Elite portable MANUAL TYPEWRITER: compact aged black '
         'enamel and metal housing, worn round glass keys, black ink ribbon, exposed metal typebars and '
         'horizontal paper platen. Its mechanical parts move without hands. It has NO eyes, mouth, limbs, '
         'face, computer screen or electric cables. ')
common=('Use case: photorealistic-natural. Create ONE new full-bleed 9:16 vertical cinematic production '
        'photograph, ideally 1080x1920. Hyperreal psychological horror and supernatural thriller, authentic '
        'early-2000s Foundation offices and ordinary city locations, realistic muted COLOR, never black '
        'and white noir. This story contains only an anomalous typewriter and ordinary people. NO ghost '
        'faces or beings in windows, sky, clouds, reflections, walls or smoke. No giant faces, no lurking '
        'monsters, no surreal architecture, no fedora detective. The anomaly alters paper ink and memory. '
        'Only the specified people appear. Real anatomy, coherent hands, elbows, hips, legs and feet, '
        'natural desk-chair-body occlusion. Do not crop off feet in a standing or walking long shot. '
        'Important faces, hands, whole bodies when shown and key props must be contained within x15%..75% '
        'and y20%..56% of the portrait; bottom40% is environmental foreground for subtitles and interface. '
        'No captions, watermarks, logos or readable text unless explicitly requested. ')
definitions=[
    (1,'typewriter_alone',machine+'Rainy night inside an old ordinary office. Typewriter alone on a dark '
     'wood desk beneath warm practical lamp, a blank cream sheet inserted and two typebars naturally '
     'raised as if typing by itself. No people. Wide environmental view; entire machine at x30%..68%, '
     'y31%..53%, bottom45% dark wood desk foreground. Faint cold blue rainy window, warm paper.',[]),
    (1,'physical_documents',machine+'Top-down close photograph of a dark wood desk with one broad cream '
     'official form in the UPPER CENTER. Paper lies nearly parallel to image axes, no hands. Typewriter '
     'at rear top edge. A newspaper and contract partially visible beside form. Main form has EMPTY '
     'untouched cream writing area x25%..72%, y31%..48%, absolutely no lettering there; crisp black ink '
     'letters will be composited later. Genuine paper fibers and shallow creases. Muted color.',[1]),
    (1,'clerk_types',employee+machine+'Same clerk seated naturally at records-office desk, surprised as '
     'his two anatomically correct hands rest on the typewriter keys. Side three-quarter WIDE shot '
     'showing entire chair, both knees and both shoes on the floor, no missing lower body behind desk. '
     'Head near y24%, both shoes above y56%; desk, typewriter and hands at y40%. Full office floor '
     'foreground, early LCD computer turned off. Muted color, no faces in rainy glass.',[1,4]),
    (2,'discipline_notice',employee+'IDENTITY MASTER. Late night modern administrative office, tired '
     'ordinary clerk sits on a physically correct office chair beside a desk, reads a disciplinary '
     'notice with one hand and rests the other on desk. Clear anxious face and natural hands, scattered '
     'papers and cold coffee. Full body head-to-shoes visible, knees bent naturally at chair height, '
     'both shoes on floor. Camera VERY FAR BACK: body ONLY30% picture height, head at y25%, shoes at '
     'y55%, centered x45%. No text on paper, no other people, no monsters. Muted modern color.',[]),
    (2,'coverup_typing',employee+machine+'Late night same office, clerk covertly types a false account '
     'to cancel his disciplinary record, focused and guilty expression. New three-quarter wide angle '
     'from side of desk, both real hands at keyboard, natural separate fingers. Seated body including '
     'both bent legs and black shoes visible in upper middle. Desk and chair physically coherent, '
     'small full body y24%..55%, lower45% empty office floor. Muted color.',[1,4]),
    (2,'notice_cancelled',employee+'Close environmental desk insert in same office: clerk relieved in '
     'background upper middle, main cream form on desk fills x24%..72%, y29%..51%, aligned straight '
     'to portrait axes with a large EMPTY cream text area between y33%..46%. One realistic resting '
     'hand only at page corner, no fingers over the blank writing area. Physical signature and stamp '
     'marks faint and illegible at edge; exact cancellation text is added later. Muted color.',[4]),
    (3,'secret_writing',machine+'Empty unlit records office after clerk left. Wide low three-quarter '
     'shot of typewriter alone working, cream paper long and curling from platen, metal typebars raised. '
     'A distant ordinary flash of lightning outside rainy window. NO ghost shapes in window or clouds. '
     'Machine entirely x27%..70%, y32%..55%, lower40% desk foreground. Blue night and warm lamp COLOR.',[1]),
    (3,'records_erased',employee+'Top-down photograph of personnel and service records on a neutral '
     'archive table, same clerk photo in upper left of central cream file. Main paper aligned straight '
     'with portrait axes, blank clean writing area x26%..72%, y33%..48% for later ink-erasure effect. '
     'No hands and no large readable words, no typewriter needed. His ID card rests at edge, its name '
     'line blank. Important photo and paper confined to upper middle. Real muted COLOR.',[4]),
    (3,'morning_home',employee+'Quiet ordinary suburban home in morning. Clerk prepares to leave for '
     'work, adjusting his grey jacket beside front door, unaware of altered records. Small complete '
     'standing body y25%..55%, both shoes visible on floor, arms naturally connected, face calm. '
     'Sunlight through ordinary windows and a glimpse of residential street; bottom45% hallway floor. '
     'No anomalous objects, no strange faces in glass, natural COLOR.',[4]),
    (4,'entry_denied',employee+'Morning at real modern Foundation entrance outside a low institutional '
     'building, badge reader glows red. One ordinary adult security guard in dark uniform firmly '
     'denies entry as clerk presents his photo ID. Two anatomically separate full standing bodies '
     'with visible shoes y26%..55%, grouped x30%..67%, natural hands and badge. Security glass booth '
     'and city street behind, lower45% paved foreground, natural COLOR.',[4]),
    (4,'colleagues_strangers',employee+'Outside same entrance, desperate clerk approaches TWO ordinary '
     'adult office colleagues in business clothes, one man and one woman, who recoil as if they have '
     'never met him. Three coherent separate figures, proper hands, all legs and shoes visible, small '
     'group between x25%..73%, full bodies only30% picture height y26%..56%. Morning city and low '
     'Foundation building, no one speaking, realistic COLOR.',[4]),
    (4,'blank_identity',employee+'Close medium view beside Foundation entrance. Clerk stares in terror '
     'at his photo ID and employment papers, both held naturally at chest level; every name line on '
     'documents is visibly blank, no readable name. One guard partly visible well behind him. Same '
     'face centered x45% y32%, both natural hands and clear blank photo badge y43%..52%, no extra '
     'fingers. Lower frame is out-of-focus paved space, realistic COLOR.',[4]),
    (5,'supervised_return',employee+machine+'Same records office, clerk escorted back under supervision '
     'of TWO ordinary Foundation staff in plain business clothes. He urgently approaches typewriter '
     'desk, visible complete walking body and both shoes, staff stand separately near doorway. '
     'Wide shot, all people small y25%..55%, x23%..72%, no fused bodies or hands. Normal COLOR, '
     'no strange figures or faces in windows. Bottom45% office floor.',[1,4]),
    (5,'keys_resist',employee+machine+'Close three-quarter insert of clerk hands trying to type while '
     'several keys and metal typebars are visibly at different heights, moving independently. BOTH '
     'hands must be anatomically correct with five fingers each and unbroken wrists, fingers hover '
     'just above keys rather than fused into them. Same clerk tense face in background y25%, whole '
     'machine and hands y35%..54%, no grotesque mechanical limbs, muted realistic COLOR.',[1,4]),
    (5,'memory_loss',employee+'In same office clerk crouches in agony beside desk with both hands '
     'pressing temples, terrified and confused. His face, hands, arms, two bent legs and BOTH black '
     'shoes fully visible and anatomically connected; suit and badge unchanged. Full crouched figure '
     'x32%..62%, y30%..55%, no body deformation or fading. Ordinary office objects behind him, lower '
     '45% empty floor, muted real COLOR. Do not add memory ghosts or extra faces.',[4]),
    (6,'external_archive',employee+'Separate off-site archive with tall paper storage shelves and '
     'ordinary daylight. One DIFFERENT adult female archivist examines an old personnel folder '
     'showing a small photograph of the exact clerk, matching it to a more recent photo on desk. '
     'No readable names or captions. Natural archivist hands, complete seated knees and shoes where '
     'visible around desk; upper-middle wide composition, lower40% archive floor, real COLOR.',[4]),
    (6,'no_recollection',employee+'Quiet interview room with a simple window, NOT a laboratory or '
     'corridor. The same clerk sits on a plain chair beside a low table, holding his old personnel '
     'record and staring at it blankly, unable to recognize his past. Complete seated body including '
     'connected hips, bent knees, both feet and shoes on floor, head y26%, shoes above y56%. '
     'No other person, no ghost face, muted natural daylight COLOR, lower44% floor.',[4]),
    (6,'last_sentence',machine+'Dark ordinary containment storage room, typewriter alone on plain '
     'desk under one overhead practical lamp, a single cream sheet with small final black typewritten '
     'lines but NO readable sentence and NO dialogue. Mechanical typebars now at rest, machine '
     'still and ominous. Full machine centered x29%..69%, y32%..54%, bottom45% desk foreground. '
     'Cold muted COLOR, no eyes, mouth, hands, limbs, monsters or faces in shadows.',[1]),
]
shots=[]
for number,(scene,name,prompt,refs) in enumerate(definitions,1):
    shots.append({'id':number,'scene':scene,'name':name,'image':f'images/shot_{number:02d}_{name}_01.png',
                  'clip':f'clips/shot_{number:02d}_{name}_01.mp4','prompt':common+prompt,
                  'reference_shots':refs,'frames':0})
thumbnail=common+employee+machine+('A hyperreal psychological horror POSTER BACKGROUND. An old black '
    'typewriter centered in the foreground emits many sheets and loose black type characters, which '
    'partly obscure the frightened clerk standing behind. His face and body OUTLINE are partially '
    'faded like erased ink, with coherent natural underlying anatomy, not mutilation. Torn personnel '
    'records and blank name photo ID surround machine. Deep burgundy-red rim light, worn paper and '
    'deep shadows. Clerk face centered x46%, y32%, whole typewriter between y42%..54%. Leave y17%..23% '
    'and y58%..64% uncluttered for exact titles added later. Background ordinary office or archive, '
    'NO giant floating faces, no ghost in window, no detective, no text, no collage. One 9:16 image.')
p={'episode':'19.5','special_edition':True,'regular_episode_number':None,'scp_number':'3043',
   'title':'EP.19.5 SCP 기밀 다큐멘터리 | SCP-3043 살인 타자기 Type 3043 — For Murder!',
   'subtitle':'자신의 인생을 수정하려 했던 남자','width':1080,'height':1920,'fps':30,
   'safe_rect':[100,300,880,1220],
   'voice':{'name':'ko-KR-HyunsuMultilingualNeural','rate':'+15%','pitch':'-16Hz',
            'reason':'이번 제공 대본의 일반 다큐멘터리보다 10~15% 빠른 낭독 조건을 적용합니다.'},
   'sentence_gap_seconds':.14,'comma_gap_seconds':.12,'ending_seconds':5,
   'timing_policy':'문장별 자연스러운 녹음 길이에 맞춰 편집하며 합성 후 속도를 변경하지 않습니다.',
   'source_sha256':hashlib.sha256((root/'source_script_01.txt').read_bytes()).hexdigest(),
   'scenes':scenes,'shots':shots,'thumbnail_prompt':thumbnail,'thumbnail_references':[1,4],
   'encoding':{'minimum_bytes':45000000,'maximum_bytes':50000000,'target_bytes':48000000,
               'audio_kbps':128,'mode':'H.264 VBR 2-Pass'},
   'exports':{'video':'scp_document_ep19_5_scp3043_01.mp4','thumbnail':'thumbnail_ep19_5_scp3043_01.png'}}
(root/'project_01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'narration_script_01.txt').write_text('\n\n'.join(' '.join(s['text'] for s in scene['sentences']) for scene in scenes)+'\n',encoding='utf-8')
(root/'narration_delivery_01.txt').write_text('\n\n'.join('\n'.join(s['spoken'] for s in scene['sentences']) for scene in scenes)+'\n',encoding='utf-8')
(root/'pronunciation_01.json').write_text(json.dumps(aliases,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'punctuation_revision_01.json').write_text(json.dumps(punctuation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'prompts/image_prompts_01.json').write_text(json.dumps(shots,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(root/'prompts/thumbnail_prompt_01.txt').write_text(thumbnail+'\n',encoding='utf-8')
shutil.copy2(base/'.tools/production/field_files/common_01/scp_logo_01.png',root/'references/scp_logo_01.png')
print('EP19.5 대본과 제작 기준을 준비하는 단계 :: ',len(scenes),len(shots),sum(len(s['sentences']) for s in scenes),flush=True)
