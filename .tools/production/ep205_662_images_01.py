import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageOps

base=Path(__file__).resolve().parents[2]
root=base/'scp_document/shorts/scp_662'
folder=root/'prompts/image_records'
folder.mkdir(parents=True,exist_ok=True)
generated=Path('C:/Users/ais_j/.codex/generated_images/01a2585b-b5dd-73b0-a9b8-8c27894896c4')
previous={
    '04_coffee':('exec-2e55f2e1-963b-4a30-8ea9-916b1e43e719.png','인물·공간 기준. 9:16 실사 격리실, 왼쪽 서양인 38세 요원과 오른쪽 작은 체구의 62세 은발 집사. 집사는 검은 정장·흰 장갑 차림으로 은색 쟁반 위 흰 커피잔을 들고 있다. 금속 받침대에는 손잡이형 작은 은제 벨, 옆에는 목재 수납장과 문서·녹음 장비. 전신과 두 발을 포함하고 깊은 바닥 전경, 차분한 조명, 글자 없음.'),
    '04_empty':('exec-7060d568-e649-44a1-89da-07ce781c01bd.png','04_coffee 사진의 동일 인물·공간·카메라·발·조명을 유지한다. 쟁반·커피잔·받침만 제거하고 집사의 흰 장갑 낀 두 손을 허리 앞에서 편하게 맞잡는다. 등장 직후 빈손 상태, 과한 인사 연기 없음.'),
    '01':('exec-88450cfb-35bc-404e-9540-0c59e0d66f00.png','동일 격리실의 손잡이형 작은 은제 벨 전체를 금속 받침대 위에서 클로즈업한 9:16 실사 사진. 호텔 누름벨이 아닌 은제 핸드벨, 손잡이부터 밑동까지 온전하게 표현. 인물 없음. 안전 영역 안의 벨, 흐린 벽·목재 수납장과 조명, 자연스러운 전경, 글자·특수효과 없음.'),
    '02':('exec-63d42173-b28b-462e-aeec-3ecdb106aff9.png','호출 전 동일한 요원만 금속 받침대의 작은 은제 핸드벨을 차분히 관찰한다. 한 손은 받침대 옆에 놓고 다른 손은 편하게 내린다. 집사나 다른 사람 없음. 전신·양다리·두 신발이 온전한 9:16 격리실 실사 사진, 같은 얼굴·의상·수납장·문서·녹음 장비, 글자 없음.'),
    '03':('exec-0dbbf9fd-119d-41b5-a0bf-44ce01dc344c.png','02 사진의 요원 얼굴·의상·자세·하체·신발·공간·카메라를 보존한다. 받침대 가까운 손으로 은제 핸드벨 손잡이를 자연스럽게 잡고 받침대 위 약 10cm 들어 한 번 가볍게 울린 직후 상태. 받침대 위 중복 벨 제거. 집사 없음. 추가 손가락·동작 중첩·효과·글자 없음.'),
}
for key,(name,description) in previous.items():
    target=folder/f'{key}.json'
    if not target.exists():
        target.write_text(json.dumps({'id':key,'source':str(generated/name),'prompt_summary':description,'prompt_note':'이전 세션에서 실제 사용한 생성 지시의 제작 요약입니다. 원본 이미지와 생성 도구 결과는 보존합니다.','generator':'built-in image_gen','attempt':1},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

selected=[]
for path in sorted(folder.glob('*.json')):
    rec=json.loads(path.read_text(encoding='utf-8'))
    key=rec['id']
    original=root/f'references/generated_{key}_01.png'
    if not original.exists():
        shutil.copy2(rec['source'],original)
    photo=Image.open(original).convert('RGB')
    initial=photo.size
    top=40 if key in ('02','03') else 0
    if top:
        photo=photo.crop((0,top,photo.width,photo.height))
    if key=='06':
        photo=photo.crop((0,0,photo.width,1100))
    photo=ImageOps.fit(photo,(1080,1920),Image.Resampling.LANCZOS)
    target=root/('references/coffee_state_01.png' if key=='04_coffee' else 'references/thumbnail_background_01.png' if key=='thumbnail' else f'images/shot_{"04" if key=="04_empty" else key}_01.png')
    if not target.exists() or key=='06':
        photo.save(target)
    rec.update(workspace_original=original.relative_to(root).as_posix(),workspace_image=target.relative_to(root).as_posix(),original_size=initial,output_size=[1080,1920],crop_top_source_pixels=top,resampling='종횡비 보존 확대와 배경 가장자리 크롭',sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    selected.append(rec)
(root/'prompts/generation_manifest_01.json').write_text(json.dumps({'generator':'built-in image_gen','assets':selected},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
shutil.copy2(base/'.tools/production/field_files/common_01/scp_logo_01.png',root/'references/scp_logo_01.png')
print('EP20.5 기존 이미지를 재생성 없이 보관하는 단계 :: ',len(selected),flush=True)
