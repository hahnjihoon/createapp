import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('shot_id')
parser.add_argument('--extra', default='')
parser.add_argument('--spatial-ref', type=Path)
parser.add_argument('--prop-ref', type=Path)
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5031_ep14'
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
shot = next(item for item in manifest if item['id'] == options.shot_id)
style = ('Use case: illustration-story, rendered as a live-action prestige-film frame. ONE landscape 16:9 frame intended for 3840x2160. '
         'Photorealistic practical materials and light, restrained human mystery, quiet patient observation. '
         'One continuous camera composition, never a grid, montage or multiple sequential positions in one picture. '
         'No text, subtitles, logos, watermarks, speech, speaking mouths, fake UI or readable reports. '
         'Leave the lower 22 percent visually quiet for captions without a banner. All human standing or walking figures include complete legs and shoes within the frame. '
         'All seated humans have naturally connected pelvis, thighs and lower legs, believable chair/table occlusion. '
         'Human hands have five anatomically natural fingers and joined wrists. No gore, wounds, torn tissue or violent injuries. '
         'This is a fictional dramatic visual reconstruction, not a claim that these impossible camera images exist in the original record. ')
identity = ('Reference 1 is ONLY the CAST IDENTITY photograph: LEFT woman = Maria Bell, early thirties, dark brown bob, gray eyes, white shirt, NAVY research coat, charcoal trousers, black flats; '
            'CENTER stocky clean-shaven man = David Lowell, mid-forties, short black crew cut, black security shirt and trousers, black boots; '
            'RIGHT bearded man = Luis Ortega, late thirties, short wavy dark hair, short beard, light gray chef jacket, tan apron, charcoal trousers and black shoes. '
            'Preserve those exact faces, ages, clothing and different builds only when that character is requested. No unspecified people. '
            'Reference 2 is ONLY SCP-5031 creature identity: tiny bowed featureless recessed dark head with no visible neck, very long dry ash-gray leathery ribbed torso, hunched back. '
            'Exactly TWO upper arms, each elbow branching into THREE long forearms = SIX lower arms and six clawed hands total. This intentional nonhuman topology is not a human anatomical error. '
            'A single pale crescent bony lower tail; hovering half a meter above ground; no legs, no feet, no extra heads, no random extra hands. '
            'A close shot may show only the explicitly requested active hand, other hands remain physically out of frame or folded behind; no severed limbs. '
            'Its physique never becomes human as the story warms; only posture, care, environment and lighting change. No glowing eyes or magical aura. '
            'Creature cannot sit on human buttocks or walk on invented legs: interpret seated or standing as a low or upright hover with the crescent tail clear of obstacles. ')
world = ('World continuity: early containment is a bare rectangular rough-concrete chamber with ONE heavy graphite steel door and a narrow secure food-transfer vestibule, '
         'cool gray practical overhead fluorescent lamps, scratched floor, no sci-fi neon. Observation room has practical glass and opaque scrim arrangements. '
         'Maria and David are cautious, never aiming guns or shouting. Luis kitchen: modest warm institutional training kitchen with stainless counters, pale tile and warm task lights. '
         'Greenhouse: sunlit glass roof, modest wood worktable, clear simple glass vases, white flowers and green foliage. '
         'Music room: aged brown upright piano and simple charcoal acoustic wall panels. Dining room: plain long wooden table, cream tablecloth, white plates, '
         'same clear vase with white flowers and green leaves, small white cake and ONE plain candle. Nobody lip-syncs or speaks. ')
references = [str(EPISODE / 'images/cast_reference.png'), str(EPISODE / 'images/creature_reference.png')]
description = shot['description']
if shot['id'] == 'scene_01_01':
    description = ('첫 프레임부터 콘크리트 격리 복도를 가로지르는 SCP-5031의 거대한 여섯 팔 그림자와 무거운 격리문을 크게 보여줍니다. '
                   '카메라는 문까지 이어지는 짧은 복도를 정면에서 안정적으로 바라봅니다. 개체 본체나 사람은 없습니다. '
                   '어두운 회청색 조명과 작은 황색 문 잠금 표시등 하나, 안정된 수평선, 긴장감 있는 원근과 명암 대비입니다. '
                   '이후 천천히 앞으로 이동할 수 있는 구도이며 첫 장면부터 비정상적인 존재가 그림자만으로 분명히 읽힙니다.')
prompt = style + identity + world + '\nPRIMARY SHOT REQUEST: ' + description
prompt += '\nShow a single clear moment of the requested action, with physically coherent object positions for a later stable continuous movement. Do not draw motion streaks, duplicate arms for motion or captions.'
if options.extra:
    prompt += '\n' + options.extra
if options.spatial_ref:
    assert options.spatial_ref.is_file()
    references.append(str(options.spatial_ref.resolve()))
    prompt += '\nReference 3 is spatial/material continuity only; use the requested camera angle and action instead of duplicating its composition.'
if options.prop_ref:
    assert options.prop_ref.is_file()
    references.append(str(options.prop_ref.resolve()))
    prompt += '\nThe final reference preserves the exact requested prop appearance only, such as the flower vase or pasta plate; do not copy its room or introduce its people.'
path = EPISODE / 'script' / (shot['id'] + '.prompt.txt')
path.write_text(prompt, encoding='utf-8')
request = {'id': shot['id'], 'prompt': prompt, 'reference_images': references, 'destination': str(EPISODE / shot['file'])}
path.with_suffix('.request.json').write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(request, ensure_ascii=False), flush=True)
