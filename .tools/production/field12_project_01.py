import hashlib
import json
import shutil
from pathlib import Path

base = Path(__file__).resolve().parents[2]
root = base / 'scp_document/video/scp_1861_ep12'
if (root / 'project_01.json').exists():
    raise RuntimeError('기존 프로젝트를 초기화하지 않습니다')
for folder in ('audio/takes', 'audio/raw', 'images', 'references', 'prompts/image_records', 'exports', 'clips', '.production'):
    (root / folder).mkdir(parents=True, exist_ok=True)

blocks = [
('비가 데려온 배', [
'''비가 내리던 밤, 한 남자가 잠수복을 입은 사람의 손을 잡았습니다.
그 사람은 자신이 구조대원이라고 설명했습니다.
비가 그치기 전에 잠수함으로 들어가야 살아남을 수 있다는 것이었습니다.
남자는 그 말을 믿었습니다.
그리고 비가 그쳤을 때, 잠수함과 함께 사라졌습니다.
몇 달 뒤 같은 비가 다시 내렸습니다.''',
'''그날 사라졌던 남자가 돌아왔습니다.
그런데 이번에는 그도 잠수복을 입고 있었습니다.
그는 이름을 기억했고, 동료와 정한 비밀 단어도 정확히 말했습니다.
그러면서도 헬멧을 벗는 일만은 두려워했습니다.
재단은 그가 살아 돌아온 것인지 확인하려 했습니다.
이 기록은 그 확인이 끝나기까지의 과정입니다.''']),
('붉은 비의 경계', [
'''SCP-1861은 예고 없이 나타나는 폭우와 안개입니다.
발생 지역도 계절도 일정하지 않았습니다.
가장 오래된 확인 기록은 천구백십육 년에 남겨졌습니다.
하지만 재단이 먼저 통제해야 하는 것은 날씨 자체보다 그 안에서 벌어지는 일이었습니다.
에단 콜과 노라 엘리스가 현장에 도착했을 때도 도로부터 차단됐습니다.
두 사람은 이번 현상의 범위와 주민들의 이동 경로를 확인했습니다.''',
'''노라가 확보한 빗물에서는 바닷물과 사람의 혈액 성분이 확인됐습니다.
검사에서는 뇌척수액 성분도 검출됐습니다.
붉은 빛은 흙먼지 때문에 생긴 것이 아니었습니다.
폭우가 덮친 구역 안에는 오래된 잠수함 한 척이 떠올랐습니다.
선체는 제일차 세계 대전 무렵 영국 해군이 운용했던 잠수함과 비슷했습니다.
그러나 이 배는 바다에서만 나타나는 것이 아니었습니다.''']),
('구조를 권하는 사람들', [
'''호수나 인공 저수지에서도 같은 잠수함이 목격됐습니다.
잠수함을 띄우기에는 너무 얕은 물에서도 배가 나타났습니다.
일부 사례에서는 얕게 고인 물 위로 함교가 올라왔습니다.
배가 떠오르면 잠수복을 입은 사람들이 밖으로 나왔습니다.
그들은 주민들을 찾아다니며 배로 대피하라고 권했습니다.
자신들이 사람을 구하러 왔다는 태도는 대체로 진지했습니다.''',
'''잠수복에는 외부 공기 공급 장치가 보이지 않았습니다.
그래도 그들은 숨이 막히거나 지치는 기색 없이 비를 맞으며 움직였습니다.
대부분은 사람처럼 말하고 질문에도 대답했습니다.
그러나 일부에게서는 말 대신 동물이나 어린아이와 비슷한 울음소리가 들렸습니다.
그들의 설명은 한 가지로 모였습니다.
비가 그치면 위험해지므로 잠수함 안으로 들어가야 한다는 것이었습니다.
그 주장을 확인하려면 배에 들어간 뒤의 일을 알아야 했습니다.''']),
('서로 다른 두 임무', [
'''재단은 두 명의 성인 남성 피험자를 같은 폭우 속으로 보냈습니다.
재단은 두 사람을 각각 D45와 D46으로 기록했습니다.
두 사람에게 내려진 지시는 서로 달랐습니다.
한 사람은 잠수함에 들어가지 않고 바깥의 변화를 관찰하도록 지시받았습니다.
다른 사람은 승무원의 안내에 따라 잠수함에 탑승해야 했습니다.
서로를 확인할 비밀 단어도 미리 정해 두었습니다.''',
'''배에 타도록 지시받은 남자는 승무원을 따라 물가로 내려갔습니다.
주변에는 구조를 기다리던 주민들도 있었습니다.
잠수복을 입은 사람들은 서둘러 그들을 해치 쪽으로 이끌었습니다.
남자는 배에 들어가기 전까지 바깥에 남은 동료를 볼 수 있었습니다.
동료도 그가 사다리를 내려가는 모습을 확인했습니다.
그 지점까지는 두 사람이 같은 장소에서 같은 사건을 보고 있었습니다.''']),
('비가 멎은 뒤', [
'''안으로 들어간 사람이 늘어날수록 해치 앞의 대기 행렬은 짧아졌습니다.
바깥에 남은 피험자는 잠수함에 오르지 않았습니다.
그에게 내려진 지시는 끝까지 거리를 유지하는 것이었습니다.
잠시 뒤 해치가 닫혔습니다.
비가 멎자 잠수함과 남아 있던 승무원들이 사라졌습니다.
물가에는 들어갔던 사람들이 돌아오지 않았습니다.''',
'''배에 타지 않고 남은 사람은 여전히 살아 있었습니다.
그가 관찰한 바깥세상에서도 즉각적인 파국은 일어나지 않았습니다.
비가 멈추면 모두 죽는다는 경고는 그 현장에서는 확인되지 않았습니다.
바닥에 남은 붉은 물도 평범한 빗물로 바뀌었습니다.
재단은 탑승자의 행방을 확인하지 못한 채 다음 출현을 기다렸습니다.
그리고 약 반년 뒤, 잠수함이 나타나는 폭우가 다시 관측됐습니다.''']),
('돌아온 탑승자', [
'''이번에는 잠수복을 입은 사람 하나가 자신을 이전의 탑승자라고 밝혔습니다.
바깥에 남았던 동료가 그를 만나러 들어갔습니다.
상대는 두 사람이 미리 정해 둔 비밀 단어를 정확히 말했습니다.
기억만 놓고 보면 그를 다른 사람이라고 단정하기 어려웠습니다.
하지만 헬멧 때문에 얼굴은 제대로 보이지 않았습니다.
재단은 먼저 탑승 이후에 무슨 일이 있었는지 물었습니다.''',
'''남자는 잠수함 안쪽이 긴 통로였다고 설명했습니다.
승무원과 주민들이 빽빽하게 들어차 있어서 몸을 돌리기도 어려웠습니다.
새로운 사람이 들어올 때마다 먼저 탄 사람들은 더 깊은 곳으로 밀렸습니다.
밖에서 본 선체의 크기라면 이미 끝에 닿았어야 했습니다.
그런데 통로는 좀처럼 끝나지 않았습니다.
배 안의 공간부터 바깥에서 관측한 구조와 맞지 않았던 것입니다.''']),
('침수와 안전 절차', [
'''탑승하고 약 한 시간이 지나자 더는 사람이 들어오지 않았습니다.
해치가 닫힌 뒤 통로 안으로 물이 차오르기 시작했습니다.
승객들은 출구로 돌아가려 했지만 비좁은 공간에서 서로에게 막혔습니다.
수면은 계속 높아졌습니다.
그때 승무원들이 잠수복을 나눠 주었습니다.
그들은 침수가 안전 절차의 일부라며 잠수복을 입으라고 지시했습니다.''',
'''남자에게는 그 지시를 따를 수밖에 없는 상황이었습니다.
함께 온 가족과 반려동물을 잠수복 안에 넣으려는 사람들도 있었습니다.
물이 차오르는 동안 승객들은 차례로 헬멧을 닫았습니다.
잠수복을 다 입자 승무원들은 다시 출입구를 열었습니다.
사람들을 배 밖으로 내보내기 시작한 것입니다.
남자는 그때 자신이 원래의 물가로 돌아왔다고 생각했습니다.''']),
('수면이 없는 세계', [
'''호수와 나무와 물가의 건물은 여전히 같은 자리에 있었습니다.
하지만 하늘을 올려다봐도 물 밖으로 이어지는 수면은 보이지 않았습니다.
주변 전체가 끝없는 물속처럼 변해 있었습니다.
그것은 단순히 마을이 물에 잠긴 모습과도 달랐습니다.
남자의 설명에 따르면 나무와 건물 자체도 다른 성질의 액체처럼 보였습니다.
발을 딛고 있던 땅도 단단한 물질로 느껴지지 않았습니다.''',
'''그럼에도 사람들은 땅 위를 걷듯 움직일 수 있었습니다.
배 안에서 잠수복을 벗지 말라고 한 이유도 그곳에서 알게 됐습니다.
먼저 헬멧을 벗은 사람들이 있었기 때문입니다.
그들의 몸은 형태를 잃고 주변의 물에 섞여 버렸습니다.
남자는 그 뒤로 잠수복을 열지 않았습니다.
먹거나 잠들지 않은 채 다른 사람들과 함께 그 세계를 돌아다녔습니다.
그 상태로 약 반년을 지냈다고 증언했습니다.''']),
('같은 얼굴의 시신', [
'''그 세계에는 살아 있는 사람들만 있었던 것이 아니었습니다.
사람과 동물의 시신이 지면에서 조금 떠오른 채 남아 있었습니다.
남자는 그들에게서 눈과 입 주변이 훼손된 모습을 봤다고 설명했습니다.
그중에는 바깥에 남겨 두고 온 동료의 시신도 있었습니다.
그래서 남자는 승무원들의 경고가 사실이었을지도 모른다고 생각했습니다.
배에 타지 않은 사람들이 전부 죽었고 자신들만 살아남았을 가능성이었습니다.''',
'''그곳에서 만난 다른 승무원들도 대부분 비슷한 경험을 말했습니다.
비가 내렸고 구조를 권유받았으며 배를 타고 그 세계로 넘어왔다는 것이었습니다.
자신이 원래의 선장이라고 소개한 사람은 잠수함을 방주라고 불렀습니다.
하지만 그가 내놓은 설명만으로 이 현상의 원인을 확인할 수는 없었습니다.
어느 날 다른 지역을 구조해야 한다는 소식이 돌았습니다.
사람들은 잠수함에 다시 모였고 남자도 그들을 따라 배에 올랐습니다.
그가 이번 폭우 속으로 돌아온 과정은 거기까지였습니다.''']),
('살아 있는 동료 앞에서', [
'''증언을 듣고 있던 동료는 여전히 그의 눈앞에 서 있었습니다.
잠수함에 오르지 않았어도 살아 있었고 지난 반년의 일도 기억했습니다.
그러나 남자는 다른 세계에서 그 동료의 시신을 봤다고 확신했습니다.
같은 사람에게 양립할 수 없는 두 결과가 남아 있는 셈이었습니다.
재단은 이 증언만으로 어느 세계가 진짜인지 결론 내리지 않았습니다.
다른 세계가 우리 세계의 미래라는 증거도 확보되지 않았습니다.''',
'''확인할 수 있는 것은 지금 돌아온 사람이 어떤 상태인지였습니다.
그래서 재단은 헬멧을 벗도록 지시했습니다.
남자는 자신이 아직 인간인지조차 모르겠다고 두려워했습니다.
그는 잠수복 속에서 살아간 시간이 자신을 바꿨을지도 모른다고 생각했습니다.
동료는 그가 이곳으로 돌아왔으니 원래 상태를 확인할 수 있을 것이라고 설득했습니다.
한동안 망설이던 남자가 마침내 헬멧에 손을 올렸습니다.''']),
('열린 잠수복', [
'''헬멧이 열리자 잠수복 안에서 많은 양의 바닷물이 쏟아졌습니다.
안쪽에는 남자의 얼굴도 몸도 없었습니다.
남겨진 것은 사람의 눈 두 개와 치아 한 세트뿐이었습니다.
재단은 그 유해가 돌아온 피험자의 것인지 검사했습니다.
결과는 신원 확인에 도움이 되지 않았습니다.
눈은 여덟 살 여자아이의 것이었고 이빨은 붉은사슴의 것이었습니다.''',
'''남자가 기억하던 이름과 비밀 단어는 그 안에 있던 물질의 출처와 맞지 않았습니다.
그가 다른 존재로 바뀐 것인지 기억만 옮겨진 것인지는 밝혀지지 않았습니다.
물속에서 봤다는 동료의 시신도 직접 확인할 수 없었습니다.
에단과 노라에게 남은 것은 증언과 검체 기록이었습니다.
누군가 돌아와 말을 했다는 사실만으로, 그 사람이 살아 돌아왔다고 판단할 수는 없었습니다.
재단은 배에 들어간 사람을 구조된 생존자로 분류하지 않았습니다.''']),
('다음 구조 요청', [
'''현재 재단의 현장 대응은 주민들이 잠수함에 접근하지 못하도록 하는 데 집중돼 있습니다.
승무원의 잠수복은 일반적인 물리력으로 파괴하기 어렵습니다.
그래서 요원들은 가능한 경우 대화와 통제로 민간인 유입을 막습니다.
폭우의 경계 밖으로 나온 승무원은 빠르게 지쳐 의식을 잃었습니다.
그들을 단순히 현장 밖으로 데려오는 방법도 정상적인 구조가 되지는 못했습니다.
현상이 끝나면 잠수함과 승무원들은 다시 사라졌습니다.''',
'''바닥에 남은 물은 평범한 빗물이 됐고 거리는 다시 일상으로 돌아갔습니다.
하지만 다음 출현을 예측할 방법은 아직 없습니다.
승무원들은 자신들이 사람을 구하고 있다고 설명합니다.
그중에는 실제로 구조를 믿고 배에 올랐던 사람들의 기억이 남아 있습니다.
그들이 내미는 손을 잡은 뒤에도 자기 자신으로 남을 수 있는지는 확인되지 않았습니다.
재단이 다음 폭우에서 지켜야 하는 것은 사람들이 배에 오르기 전의 마지막 경계였습니다.'''])
]

boarding_lines = blocks[4][1][0].splitlines()
blocks[4][1][0] = boarding_lines[0]
blocks[4][1][1] = '\n'.join(boarding_lines[1:] + [blocks[4][1][1]])

visuals = [
'Night in a modest lakeside English town, heavy dark red tinted rainfall, a lone small adult civilian under a streetlamp sees ONE distant old brass-helmet diver extending an open gloved hand. Very wide fullbody composition, both complete adults in middle third, feet on wet pavement. No submarine yet, no other people.',
'A First World War British B-class submarine has impossibly surfaced in the SMALL shallow town boating lake. Low narrow riveted black hull, small early conning tower, warm circular open hatch light, no modern fins, no missiles. Rain and mist, boathouse and willow trees behind. No people. Strong readable silhouette.',
'Ethan Cole and Nora Ellis stand at a road closure beside the SAME boating lake, both FULL BODY including boots, separated silhouettes, looking toward the red rain. Ethan holds a simple torch, Nora carries a closed field sampling case. Two actors only, tiny defocused parked van behind. No text on barriers.',
'Close insert of Nora gloved hands holding one clear sealed glass vial of dark red watery rain against a small flashlight, her field case on a dry sheltered tabletop. Hands and vial anatomy natural. Red is diluted water, no tissue, no injury, background contains an unfocused lake and old conning tower.',
'ONE old deep-sea diver walks along the town pavement in red rain, front three-quarter FULL BODY boots visible. Worn tan canvas diving suit, aged brass round helmet with circular glass front port, heavy belt, brown leather boots and dark gloves, NO air hose or breathing tank. Empty dark glass not a skull. Serious realistic historical gear.',
'Two old brass-helmet divers patrol the rainy lakeside town street. One offers an open gloved palm to an offscreen resident, the other looks down the street. No ordinary humans. Entire bodies and both boots visible, no air hose or external breathing equipment, dark helmet ports, bottom22 percent clear paving.',
'The SAME two male subjects prepare beside the lake before boarding, medium wide TWO SHOT showing complete bodies, observer navy LEFT and boarding ochre RIGHT. The observer passes a small folded waterproof note to the boarding man, both gloved hands separated naturally. The old low submarine and rain behind. A quiet deliberate decision, no dramatic handshake.',
'The SAME ochre-jacket boarding man stands on the old submarines top platform beside its circular open hatch, a canvas-and-brass diver next to him. Fullbody including both boots on the wet steel deck, both feet supported, no person half inside hatch, no visible descent. Small boating lake close to bank, stable geometry.',
'Inside the entrance of the old submarine, SAME ochre-jacket boarding man plus FOUR adult civilians stand in a cramped orderly queue looking down a narrow riveted corridor. Damp metal walls, old exposed pipes, tungsten lamps. All adults unhelmeted, a brass-suit crew member far ahead. Medium wide knee-up framing with hips and arms anatomically intact. No children, no pets, no water inside yet.',
'The SAME navy-jacket observer stands alone FULL BODY on the same shore after the rain has stopped. His shoes and legs visible on wet paving. The boating lake is empty; the submarine and every diver are ABSENT. Muted grey dawn, closed boathouse, quiet reflection, empty space where the vessel had been.',
'Months later the SAME lake in red night rain, the SAME navy-jacket observer faces ONE brass-helmet diver at respectful talking distance. Fullbody two-shot all four feet visible and separate. The old submarine is small in mist behind. No other actors. Diver identity is D46 but face fully hidden behind dark port, never depict curly-haired face inside.',
'Close restrained face-and-helmet two-shot: SAME navy observer on LEFT, SAME round brass helmet on RIGHT. Observer recognises the answer but is concerned. Glass in helmet port dark and unreadable, no luminous eyes, no face, no skull. Rain beading on brass and cheeks, natural adult face and hands if shown.',
'Reconstruction of boarding testimony: interior old submarine narrow corridor, SAME ochre-jacket man and FOUR adult civilians densely but safely standing, all human and unhelmeted. Corridor recedes much further than the small outside hull could contain. Straight physical walls, pipes and repeated dim tungsten lamps, no Escher geometry no distortion.',
'Later in same corridor floodwater has risen to adult WAIST level. SAME ochre-jacket male has put on worn tan canvas diving suit and round brass helmet, plus FOUR adults in similar closed suits, waiting upright. Every person has one head two shoulders connected arms; lower body naturally underwater. Water believable brown-black, no injuries, no children, no visible screaming faces.',
'Alien submerged version of SAME English lakeside town, ONE canvas-brass diver walks on paved ground underwater. Very wide complete diver with boots visible. Entire view has deep clear teal water and suspended fine particles, no water surface or air ceiling anywhere. Boathouse, willow trees and lamp posts recognizable but hazy, liquid light gently softens edges. No warped image no bubbles from helmet no fish no extra figures.',
'Wide submerged town landscape with recognizable boathouse and lake bank in deep clear teal, THREE distant canvas-brass divers walking in a line with full bodies intact. Tall lamp and trees extend into endless dark water overhead. Quiet foreign space, uncanny continuous liquid medium, no waterline, no distorted tree faces, no dead bodies or gore.',
'Underwater memory: SAME ochre mans closed brass-suit figure in foreground full body, observing a distant motionless ADULT figure in navy clothing suspended horizontally slightly above paved ground. Distant face completely shadowed and unidentifiable, fully clothed, no injuries blood or anatomy. Teal infinite water, no surface, boathouse and willow set consistent.',
'One older brass-helmet diver who claims to be the captain stands FULL BODY beside the submerged submarines low conning tower, white faded stripe on helmet, tan canvas and heavy boots. One standard brass diver listens at distance. Teal submerged environment and no waterline, no command room, no royal insignia no fantasy armour.',
'Back in PRESENT red rain, SAME navy observer faces the SAME standard brass diver beside lake. Medium wide fullbody two-shot with plenty of clear pavement below boots. Observer gently gestures toward the intact closed helmet; diver remains hesitant with hands at sides. Submarine dim in background, no other people.',
'Close insert of the SAME standard brass helmet and BOTH dark gloved hands of its wearer lightly resting on release collar before removal. Helmet still CLOSED, port dark, no visible head or face. Brass screw collar is intact believable antique engineering, no duplicated fingers, no taking-off action, no arms detached.',
'Immediately AFTER helmet removed: an EMPTY tan canvas diving suit collapsed naturally on wet lakeside paving beside a separate brass helmet. Clean seawater drains from neck opening. NO person inside NO visible organs NO bones eyes teeth flesh blood or wound. The SAME navy observer stands FULL BODY a safe step back with both shoes visible. Serious rain and torch light, avoid monster appearance.',
'Nora Ellis and Ethan Cole FULL BODY under a small field canopy at dawn, both matching master references. Nora places a closed OPAQUE evidence container inside foam field case on waist-high table while Ethan reviews a plain clipboard. No readable text no specimen visible no gore. Natural table-body occlusion, hips legs boots visible beside table, no seated body.',
'Final containment of new appearance: Ethan and Nora FULL BODY at the road boundary by same lake, holding civilians back with calm open palms. TWO adult civilian silhouettes stand behind barrier, distant ONE brass diver beyond it extends hand. Rain red and submarine far behind. Keep all legs and boots present, clean separate silhouettes, no armed confrontation.',
'Same boating lake and modest town street after storm, empty rainwashed paving in foreground, willow and boathouse reflected in ordinary water, pale dawn. No submarine no people no divers no mysterious silhouettes. A small orange barrier remains at side, no text. Calm but unresolved wide cinematic ending.'
]

style = '''Use case: photorealistic-natural. ONE landscape 16:9 full-bleed production photograph for a serious live-action SCP documentary thriller, target1920x1080. Not a collage montage contact sheet or split panel. Modern English lakeside setting, real camera optics35mm, realistic physical water and rain, restrained teal/amber palette, practical lights, modest grain, readable midtones. RED RAIN IS ONLY tinted rain, no explicit gore. All standing/walking actors have anatomically connected pelvis knees legs and BOTH boots completely visible with breathing room. Close inserts intentionally omit legs only when requested. No amputations fused limbs extra fingers, no random faces or figures. Keep main story inside x6..94% and y7..79%, bottom18% is quiet natural paving/water/background for captions. No text titles readable lettering logos watermarks or subtitles. Never generate eyes teeth or wounds. Nobody speaks or lip-syncs. Frozen single clear event with stable straight geometry. Reuse reference locations and EXACT relevant actors only; a reference showing two actors does not require both in this shot.''' 

utterances = []
shots = []
scenes = []
source = ['EP.12 SCP 현장 기밀 다큐멘터리 | SCP-1861 윈터스하이머호의 승무원들', '부제: 구조를 거절해야 하는 밤', '', '11화와 사건·등장인물이 이어지지 않는 독립 사건입니다. 에단과 노라는 시리즈의 기존 현장 조사자로만 등장합니다.', '1920×1080 / 16:9 / 30FPS / H.264 AAC / 실제 발화 길이 기준 약12~15분 예상', '로컬 Qwen3 승인 남성 음색 한 명 / 하십시오체 제3자 나레이션 / 직접 대사 없음', '문장별 개별 녹음 / 쉼표는 어절 경계에서 구절별 합성 후 짧은 쉼 유지 / 합성 후 속도 변경 없음', '장면12개 본편24컷 / 조사실 없음 / 자막 문장부호 없음 / 원작의 미해결 부분을 확정하지 않음', '']
for si, (title, sections) in enumerate(blocks, 1):
    scene = {'id': si, 'title': title, 'shots': []}
    source += [f'SCENE {si:02d}. {title}', '']
    for ci, section in enumerate(sections, 1):
        sid = len(shots) + 1
        shot = {'id': sid, 'scene': si, 'cut': ci, 'image': f'images/shot_{sid:02d}_01.png', 'clip': f'clips/shot_{sid:02d}_01.mp4', 'direction': visuals[sid-1], 'prompt': style + '\nEXACT SHOT: ' + visuals[sid-1]}
        shots.append(shot)
        scene['shots'].append(sid)
        source += [f'CUT {ci:02d}', '화면: ' + visuals[sid-1], '', '나레이션']
        for text in section.splitlines():
            uid = len(utterances) + 1
            spoken = text.replace('SCP-1861', '에스씨피 일팔육일').replace('D45', '디 사십오').replace('D46', '디 사십육')
            parts = [part.strip() for part in spoken.rstrip('.').split(',') if part.strip()]
            utterances.append({'id': uid, 'scene': si, 'shot': sid, 'voice': 'narrator', 'text': text, 'spoken': spoken, 'parts': parts, 'take': f'audio/takes/utterance_{uid:03d}_01.wav'})
            source.append(text)
        source += ['']
    scenes.append(scene)

source += ['고정 엔딩', '검은 배경 흰색 SCP 로고', 'SCP-1861', 'THE CREW OF THE HMS WINTERSHEIMER', 'OBJECT CLASS: KETER 붉은색', 'SECURE. CONTAIN. PROTECT.', '확보. 격리. 보호.', '', '각색 구분', '붉은 비 잠수함 승무원 두 피험자의 실험 반년 뒤 재회 침수 잠수복 액체 세계 헬멧 제거와 검체 결과는 PeppersGhost의 원작 설정을 바탕으로 재구성했습니다.', '에단과 노라의 현장 배치 물가의 영국식 마을 세부 미술과 개별 관찰 행동은 이번 영상의 창작 재연입니다.', '배에서 나오면 우리 세계가 파괴된다는 승무원의 주장을 사실로 단정하지 않습니다.', '복귀한 잠수복의 주체가 원래 피험자와 동일한지 미해결로 유지합니다.', 'https://scp-wiki.wikidot.com/scp-1861', '원작 PeppersGhost / CC BY-SA 3.0', '']
source_path = root / 'source_script_01.txt'
if not source_path.exists():
    source_path.write_text('\n'.join(source), encoding='utf-8')
(root / 'narration_script_01.txt').write_text('\n\n'.join(u['text'] for u in utterances)+'\n', encoding='utf-8')
(root / 'narration_delivery_01.txt').write_text('\n\n'.join(u['spoken'] for u in utterances)+'\n', encoding='utf-8')
for name in ('ETHAN_COLE_FA027', 'NORA_ELLIS_FR026'):
    for item in ('identity_master_01.png', 'profile_01.txt'):
        shutil.copy2(base / '.tools/production/field_files/characters' / name / item, root / 'references' / f'{name}_{item}')
for suffix in ('wav', 'txt', 'json'):
    src = base / f'scp_document/shorts/scp_662/references/voice_narrator_01.{suffix}'
    if src.exists():
        shutil.copy2(src, root / f'references/voice_narrator_01.{suffix}')
shutil.copy2(base / 'scp_document/shorts/scp_458_ep20_5/references/scp_logo_01.png', root / 'references/scp_logo_01.png')
p = {'episode': 12, 'series': 'SCP 현장 기밀 다큐멘터리', 'scp_number': '1861', 'title': source[0], 'subtitle': '구조를 거절해야 하는 밤', 'independent_of_episode11': True, 'object_class': 'KETER', 'width': 1920, 'height': 1080, 'fps': 30, 'voice_engine': 'local Qwen3-TTS 1.7B Base', 'voice_reference': 'references/voice_narrator_01.wav', 'direct_dialogue': False, 'audio_speed_processing': 1.0, 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(), 'scenes': scenes, 'shots': shots, 'utterances': utterances, 'exports': {'video': 'ep12_scp1861_01.mp4', 'thumbnail': 'thumbnail_ep12_scp1861_01.png'}, 'sources': [{'url': 'https://scp-wiki.wikidot.com/scp-1861', 'author': 'PeppersGhost', 'license': 'CC BY-SA 3.0'}], 'review': {'direct_audio_listening': False}}
project = root / 'project_01.json'
project.write_text(json.dumps(p, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('12화 독립 사건 대본과 화면 구성을 저장하는 단계 :: ',len(utterances),'문장',len(shots),'컷',sum(len(u['text']) for u in utterances),'자',flush=True)
