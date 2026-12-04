import hashlib
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_7589'
stage = sys.argv[1]

if stage == 'plan':
    photos = json.loads((root / 'prompts/photo_plan_01.json').read_text(encoding='utf-8'))['images']
    pending = json.loads((root / '.production/visual_fixes_01.json').read_text(encoding='utf-8'))['pending']
    images = []
    for item in pending:
        source = next(x for x in photos if x['name'] == item['name'])
        refs = [source['image']]
        if 'facility_alarm' in item['name']:
            instruction = 'Input 1 is the edit target. Remove EVERY human, vampire, werewolf, creature, face and limb from the image, including ALL foreground and background figures. Reconstruct their former areas as coherent empty snowy ground, perimeter fence and real modern concrete facility architecture. Keep the same European mountain Foundation compound, high concrete walls, security fences, open service gate, RED emergency warning lights and cold falling snow. The entire frame must contain ZERO PEOPLE and ZERO CREATURES. This is an aftermath LOCATION photograph, not an action shot. '
            if item['name'].endswith('_v02'):
                instruction += 'Use a closer practical side view of the open security gate and damaged fence, empty road visible beyond. '
            elif item['name'].endswith('_v03'):
                instruction += 'Use a medium low angle emphasizing a red emergency beacon, snow on the barrier and EMPTY driveway. '
            else:
                instruction += 'Keep a wide exterior establishing view with the whole concrete compound and gate visible. '
        elif 'discarded_collars' in item['name']:
            instruction = 'Input 1 is the edit target. Remove ALL people, women, men, vampires, werewolves, creatures, faces and limbs completely. Reconstruct a genuinely EMPTY secure medical-containment corridor under red emergency lamps. Keep opened cell doors, scattered damaged non-graphic medical carts, dropped sheets and discarded BLACK identification collars on the floor. No figure may appear in any doorway or reflection. ZERO PEOPLE and ZERO CREATURES. This image only shows physical aftermath clues; do NOT invent an escaping person or a pursuing monster. '
            if item['name'].endswith('_v02'):
                instruction += 'Frame from floor height toward a broken medical cart and several discarded collars in foreground. '
            elif item['name'].endswith('_v03'):
                instruction += 'Create a close practical detail of one discarded black identification collar, with an OPEN EMPTY containment-room door visible behind it. '
        elif 'nora_counts_arrivals' in item['name']:
            refs += ['references/nora_master_01.png']
            instruction = 'Input 1 is the edit target. Input 2 is the EXACT permanent NORA ELLIS actress. The lower crouching man in input 1 remains exactly Ethan and must NOT change. Correct ONLY the person leaning over the UPPER stone balustrade: that upper person must be exactly FEMALE Nora from input 2, emerald GREEN eyes, dark CHESTNUT LOW PONYTAIL clearly visible, small mole below HER RIGHT eye, NAVY jacket over GRAY shirt, silver-rim black watch RIGHT wrist, earpiece LEFT ear. Remove any duplicated male Ethan facial appearance from that upper person. There must be exactly TWO investigators total: ONE Ethan below and ONE Nora above, no third investigator. Keep the same crypt geometry, distant vampire adults, lights and action direction.'
        elif 'secondary_recruitment' in item['name']:
            refs += ['images/s04_04_new_red_irises_v01_01.png']
            instruction = 'Input 1 is the edit target. Preserve the black-bob senior vampire woman EXACTLY and preserve the alley, framing, lighting and physical action. Change ONLY the OTHER TWO recruited residents so they are clearly NOT Ethan and NOT Nora. The male recruit is an older stocky olive-skinned adult man, balding head, broad round face, thick SALT-AND-PEPPER BEARD and heavy eyebrows, wearing an ordinary brown civilian coat with NO field gear. The female recruit is the exact anonymous curly BLACK-haired adult female patient from input 2: same face, broad features and shoulder-length curls, NOT a low chestnut ponytail, NO beauty mark under right eye, wearing the existing civilian burgundy scarf and coat. Both have subtly crimson vampire irises. No extra people, no change to senior black-bob woman, no Foundation watches or earpieces on the recruits.'
        elif 'family_photo_pause' in item['name']:
            refs += ['images/s04_04_new_red_irises_v01_01.png']
            instruction = 'Input 1 is the edit target. Input 2 gives ONLY the exact anonymous newly infected curly BLACK-haired adult woman from the earlier hospital scene. Replace ONLY the real seated womans facial identity and hairstyle in input 1 with that exact ordinary adult patient from input 2: same broad natural face, shoulder-length black curls, no chestnut ponytail, NO beauty mark beneath right eye. She must NOT resemble Nora. Preserve the burgundy civilian blouse, seated pose, hands, framed family photo, warm living-room lighting, furniture and original composition. Match the inserted face naturally to the warm lighting. Maintain restrained distressed human emotion and subtly dark-red irises, no gore, no text.'
        elif 'waiting_alley' in item['name']:
            refs += ['references/patient_master_01.png']
            instruction = 'Input 1 is the edit target. Input 2 supplies ONLY the exact first returned PATIENT identity. Change ONLY the distant/right-side male patient: give him the exact short dark-blond hair, light stubble and face from input 2, light-GRAY hospital PYJAMA shirt AND trousers, BARE FEET, NO shoes, NO outer coat. Preserve the black-bob vampire woman, other adult vampires, village architecture, rain, lighting and existing framing. Make him physically the same patient who has just left hospital. Ordinary human anatomy, pale skin, restrained crimson irises, no zombie decay, no blood.'
        elif 'emergency_corridor' in item['name']:
            instruction = 'Input 1 is the edit target. Change ONLY the male patients eye state and expression: BOTH eyelids must be FULLY CLOSED and face entirely still and relaxed, as he has not revived yet. He remains fully clothed under the opaque white sheet. Preserve exactly his facial identity, gurney, medical staff, hospital corridor, lighting, composition and all other details. No visible red irises, no wounds, no blood. This is a non-graphic fictional emergency scene before the supernatural movement begins.'
        elif 'mortuary_hand' in item['name']:
            instruction = 'Input 1 is the edit target and continuity reference. Reframe into ONE NEW cinematic close-up of ONLY the same adult male patients HAND resting at the edge of opaque white sheet on clinical bed, fingers just beginning to curl and tense, visible metal bed rail and cold fluorescent hospital room. The entire FACE and HEAD must be OUTSIDE the frame, so no eyes are visible. Preserve natural male hand anatomy with five fingers and same gray hospital-pyjama sleeve. No wounds, no blood, no extra hands, no text. Wide 16:9 full-bleed photo.'
        elif 'high_wall_evidence' in item['name']:
            refs += ['references/character_master_01.png', 'references/village_master_01.png']
            instruction = 'Input 1 is the edit target, input 2 fixes the exact Ethan actor, input 3 fixes the same village architecture. Correct the physical clue: the unusual HAND-PRESSURE marks and a personal item are HIGH on an UPPER-FLOOR stone wall/roof ledge, at least FOUR METERS above street, clearly out of ordinary human reach. Ethan stands down on wet cobblestones and looks UP with a flashlight. He must NOT crouch near low marks and must NOT touch the high evidence with his hands. Keep exact Ethan face, CHARCOAL jacket, black clothes/gloves, LEFT-wrist watch, RIGHT-ear earpiece. Use a grounded low three-quarter camera to show both Ethan and genuinely high evidence in the same coherent scene. Preserve village, rain and Gothic realism. No labels or text.'
        else:
            instruction = 'Input 1 is the edit target. Change ONLY the small background medical ECG monitor: replace any wavy signal with ONE completely FLAT horizontal GREEN line across the black display, no pulses and no peaks. The subject is biologically dead but anomalously moving. Preserve ALL people, exact Ethan and Nora faces, pose, patient, camera, furniture, lights, composition and every other detail. No added text, no other change.'
        name = source['name'] + '_fix02'
        mode = 'precise-object-edit' if any(x in item['name'] for x in ['facility_alarm', 'discarded_collars']) else 'identity-preserve'
        images.append({'name': name, 'replaces': source['name'], 'references': refs, 'image': source['image'].replace('_01.png', '_02.png'), 'prompt': 'Use case: ' + mode + '. Edit an existing photorealistic cinematic frame, full-bleed 16:9. ' + instruction + ' No watermarks, collage, panels, black bars or captions.', 'reason': item['reason']})
    (root / 'prompts/visual_fix_plan_01.json').write_text(json.dumps({'tool': 'built-in image_gen', 'images': images}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 화면 연속성 수정 설계하는 단계 :: ', len(images), flush=True)

if stage == 'register':
    name, generated = sys.argv[2:4]
    items = json.loads((root / 'prompts/visual_fix_plan_01.json').read_text(encoding='utf-8'))['images']
    item = next(x for x in items if x['name'] == name)
    target = root / item['image']
    shutil.copy2(generated, target)
    record = dict(item)
    record['generated_path'] = generated
    record['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    path = root / 'prompts/visual_fix_manifest_01.json'
    manifest = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'tool': 'built-in image_gen', 'images': []}
    manifest['images'] = [x for x in manifest['images'] if x['name'] != name] + [record]
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 연속성 수정 이미지 보관하는 단계 :: ', name, flush=True)

if stage == 'apply':
    base_images = json.loads((root / 'prompts/photo_plan_01.json').read_text(encoding='utf-8'))['images']
    if any(not (root / x['image']).exists() for x in base_images):
        raise RuntimeError('본편과 썸네일 이미지 생성을 먼저 완료해야 합니다.')
    fixes = json.loads((root / 'prompts/visual_fix_manifest_01.json').read_text(encoding='utf-8'))['images']
    plan = json.loads((root / 'prompts/visual_fix_plan_01.json').read_text(encoding='utf-8'))['images']
    if {x['name'] for x in fixes} != {x['name'] for x in plan}:
        raise RuntimeError('연속성 수정 이미지 누락')
    p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
    for shot in p['shots']:
        fix = next((x for x in fixes if x['replaces'] == shot['name']), None)
        if fix:
            shot['image'] = fix['image']
    p['visual_continuity_fixes'] = len(fixes)
    (root / 'project_01.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    path = root / 'prompts/generation_manifest_01.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['continuity_fixes'] = fixes
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    (root / '.production/visual_fixes_01.json').write_text(json.dumps({'pending': [], 'completed': [{'name': x['replaces'], 'image': x['image'], 'reason': x['reason']} for x in fixes]}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 6화 연속성 수정 반영하는 단계 :: ', len(fixes), flush=True)
