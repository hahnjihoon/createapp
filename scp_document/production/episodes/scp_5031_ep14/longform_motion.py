import json,sys,hashlib,shutil,time,subprocess
from pathlib import Path

BASE=Path(__file__).resolve().parents[4]
E=BASE/'scp_document/video/scp_5031_ep14'
W=E/'work/long03'
R=E/'review/long03/motion'
for folder in (W,R):
    folder.mkdir(exist_ok=True,parents=True)
actions=[
('insert_01_01',121,'Tight cinematic close up. A thin gray clawed hand slowly lowers its fingertips toward the luminous white lily and stops just short of contact. The single white lily barely sways. Static dark concrete background, fixed camera.'),
('scene_06_01',129,'Two colleagues walk away from the camera at an even pace down a concrete corridor, a woman with short dark hair in a navy coat on the left and a male cook in a grey shirt and tan apron on the right carrying a tray. Both walk straight ahead, their backs to the viewer. Smooth tracking shot.'),
('scene_02_03',105,'Two guards in black uniforms walk away normally in a concrete corridor. Both keep walking forward, backs to camera. Slow, steady gait, locked surveillance view.'),
('insert_02_02',97,'Extreme close-up of a grey creature gently bowing its smooth head closer to sniff the rice on a steel tray. Still dim concrete room. The heavy shoulders rise slightly with a breath. Fixed camera.'),
('insert_03_02',113,'A slender gray hand lightly taps the metal rim of an empty tin cup with the tip of a claw. The cup remains upright in place on the concrete. A small natural movement, still camera.'),
('insert_04_03',97,'Closeup of gray fingers delicately lowering a red apple slice against the other slices in a ceramic bowl and pausing. Still shot in an industrial room, the other bowls stand still.'),
('insert_05_01',97,'A long gray claw tip slowly touches the red crayon on white paper. The crayon rolls slightly and rests on the paper. Closeup, locked camera.'),
('insert_06_02',113,'A round silver hand mirror in a bony gray hand reflects the bowed head of an eyeless creature as it tilts its head slightly to one side. The mirror remains steady. Concrete wall, stationary camera.'),
('insert_07_01',81,'Macro footage of a thin golden stream of cooking oil flowing steadily from the tipped glass bottle into a stainless frying pan. Still warm kitchen light and a small blue flame. Steady camera.'),
('insert_07_02',121,'A close up of real diced onions gently sizzling in hot oil. The tiny bubbles of oil move. Soft steam rises. The stainless steel pan is steady. Warm tungsten light.'),
('insert_08_01',113,'Drops of water drip off the hanging strands of cooked spaghetti into the bubbling saucepan, tongs held steady above the water by one gray hand. Soft steam. Still kitchen close up.'),
('insert_08_03',81,'Drops of red tomato sauce fall slowly from the ladle into the pot, rising steam in warm light. A gray hand keeps the steel ladle steady. Steady camera food documentary closeup.'),
('insert_09_01',113,'Extreme natural macro of a round clear drop of dew hanging from a green leaf. The droplet slowly falls from the leaf. Plants in a sunlit greenhouse remain softly out of focus. Static camera.'),
('insert_09_03',113,'A short haired woman in a navy jacket with a white blouse carefully adjusts the angle of a white lily she is holding. She watches the green stem with quiet concentration, lips closed. Bright greenhouse, closeup.'),
('insert_09_04',81,'A few tiny air bubbles rise to the surface in a clear glass vase of still water filled with green lily stems in sunlight. The stems stay in place. Macro photography, fixed camera.'),
('insert_10_04',113,'Top down, close-up of a gray clawed hand softly playing three neighboring notes in succession on a wooden upright piano. The fingertips lift a little and lower again, each white key moves separately. The hand stays in one position. Locked shot.'),
('scene_10_05',105,'A man in a plain black uniform stops walking in a concrete hallway and turns his head a fraction to listen near the open doorway of a warm music room. His face is calm, mouth closed. Steady camera.'),
('insert_11_01',113,'A man in a chef jacket slowly spreads a soft white cotton tablecloth over the wooden dining table with both hands. The fabric settles. Close shot, warm lighting.'),
('scene_11_02',105,'A woman with a short bob and a navy coat gently sets down the cylinder vase filled with white lilies and withdraws her hands. The dining table remains still. Warm, steady shot.'),
('insert_11_05',89,'One long gray hand gently wipes a little red sauce off the white rim of a spaghetti plate with a folded napkin. Simple kitchen detail, steady camera.'),
('insert_12_01',81,'Close shot of a hand holding a burning match to the wick of one white candle. Flame catches and hand slowly withdraws. The white birthday cake remains still.'),
('insert_12_05',97,'A fine curl of smoke rises gently from the blackened tip of the single unlit candle on a little white cake. Warm dark bokeh. Still camera, macro film.'),
('scene_12_05',105,'A slender grey hand slides the white pasta plate a short distance toward the woman in navy. Her hand receives the plate. Steady close-up of hands and plate at a warm dinner table.'),
('scene_13_03',97,'A close-up of a single gray clawed hand already raised in greeting. The fingers slowly open just a little. Warm evening light, flowers stay still in the background.'),
('insert_13_05',105,'Quiet close-up of a black uniformed guard watching the dinner table, blinking once, his tense expression softens just slightly. His lips remain closed. Still camera.'),
('insert_14_01',105,'A gray fingertip gently tamps a few crumbs of dark soil against a small green seedling in a terracotta pot. The seedling is steady. Warm greenhouse macro, fixed camera.'),
('insert_01_02',97,'Two serious people look through a small glass window, the woman with the short dark bob leaning a little closer, the guard remains still in the background. Quiet faces, mouths closed. Camera locked.'),
('insert_04_04',89,'A woman in a navy lab coat glances down from a wall clock and looks ahead with focused eyes. Calm, lips closed. Static camera, still concrete room.'),
('insert_05_04',97,'The guard with short black hair briefly glances at the woman then looks ahead again, a very small movement, lips closed, fixed camera.'),
('insert_08_05',97,'A chef and the short haired woman both gaze down at a meal just below camera level. They exchange a quiet smile with their lips closed. Still warm kitchen.'),
('insert_12_07',97,'Close up, seated chef in grey with a short beard gently turns his fork, studying the pasta with a quiet smile, lips closed. Steady dining room light.'),
('insert_14_04',97,'A gray eyeless creature slowly lowers its bowed head closer to a small green plant in a clay pot on a greenhouse table. Warm light. Static camera.')]
actions.extend([
('scene_01_01',129,'A cinematic tracking shot moves steadily and slowly straight down the concrete corridor approaching a sealed metal door. A single amber indicator glows. The same long multi-armed shadow rests on the concrete floor. The door remains closed. Smooth slow dolly forward.'),
('insert_02_03',97,'A gray claw tip gently rolls one whole small potato an inch toward the far corner of a rectangular metal tray of rice. Both golden potatoes remain in the tray. The grains and the other potato stay still. A close top-down shot.'),
('insert_03_04',89,'Close up of a pale open hand motionless against a sheet of glass at left. A curved gray claw on the right approaches the glass slowly and stops before touching it. Delicate, restrained movement. A fixed shot.'),
('scene_04_05',113,'A gray hand gently lowers the single white porcelain bowl by its rim onto the stack of identical white bowls on a steel tray. The white ceramic bowls remain rigid and upright. Still close-up of the hand and bowls in dim light.'),
('scene_05_02',121,'A floating gray tailed creature slowly reaches one long finger toward the crayons on the wooden table. The tail remains curled above the floor. The other arms remain hanging down in the same pose. Still wide cinematic shot of the concrete room.'),
('insert_07_05',97,'A gray claw adjusts the final thin mushroom slice into a neat row with two other slices on a wooden cutting board. Closeup profile shot. The pieces keep their round shape, the silver knife lies still on the board.'),
('insert_11_06',97,'A man in a black security uniform looks into the room, turning his head a little. A subtle look of surprise comes over his expression, mouth closed. A quiet close-up, lit by soft warm light.'),
('insert_13_02',97,'A gray clawed hand hanging beside the white tablecloth gradually opens its fingers and lifts up a little. Soft evening light falls over the long fingers. A steady close-up. The vase of white lilies remains blurred in the background.')])
plan=[]
for ix,(name,frames,prompt) in enumerate(actions):
    plan.append(dict(id=name,image='images/insert_12_10.png' if name=='insert_12_07' else f'images/{name}.png',frames=frames,prompt=prompt,prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),seed=503500+ix))
file=E/'script/motion_plan_04.json'
file.write_text(json.dumps(plan,indent=2),encoding='utf-8')
engine=Path(__file__).with_name('motion.py')
if '--plan-only' in sys.argv:
    sys.exit(0)
if '--wait' in sys.argv:
    while not (E/'audio/long03_b/selected.json').is_file():
        time.sleep(10)
if not all((E/'motion/prompt_cache'/(q['prompt_sha256']+'.pt')).exists() for q in plan):
    with (W/'motion_encode.log').open('w',encoding='utf-8') as log:
        subprocess.run([sys.executable,'-X','utf8','-u',str(engine),'encode','--plan',str(file)],stderr=log,stdout=log,check=True)
for ix,q in enumerate(plan):
    if '--through' in sys.argv and ix>=int(sys.argv[sys.argv.index('--through')+1]):
        break
    name=q['id']
    source=E/'motion'/f"{name}_seed{q['seed']}_{q['frames']}f.mp4"
    assert (E/q['image']).is_file()
    if not source.with_suffix('.json').is_file():
        while int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).strip().splitlines()[0])<12500 or int(subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits'],text=True).strip().splitlines()[0])>74:
            time.sleep(10)
        assert shutil.disk_usage(E).free>25*(1024**3)
        with (W/f'{name}_ltx.log').open('w',encoding='utf-8') as log:
            subprocess.run([sys.executable,'-X','utf8','-u',str(engine),'generate','--plan',str(file),'--shot',name,'--seed',str(q['seed']),'--frames',str(q['frames']),'--width','960','--height','544'],stdout=log,stderr=log,check=True)
    if not (R/f'{name}.jpg').is_file():
        ns=[round((q['frames']-1)*i/5) for i in range(6)]
        expression='+'.join(f'eq(n\\,{i})' for i in ns)
        subprocess.run([str(BASE/'.tools/bin/ffmpeg.exe'),'-nostdin','-y','-v','error','-i',str(source),'-vf',f'select={expression},scale=448:254,tile=3x2','-frames:v','1','-q:v','2',str(R/f'{name}.jpg')],check=True)
    print('실제 동작을 생성하고 구간을 확인하는 단계 :: ',ix+1,name,flush=True)
