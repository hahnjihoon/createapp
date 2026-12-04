import hashlib
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[2] / 'scp_document/video/scp_6717'
p = json.loads((root / 'project_01.json').read_text(encoding='utf-8'))
stage = sys.argv[1]

if stage == 'record':
    source_path = Path('C:/Users/ais_j/.codex/attachments/2d3a8b9a-291c-4ca0-be98-17ad87bd0fdb/Pasted text.txt')
    source = source_path.read_text(encoding='utf-8')
    chunks = re.split(r'(?m)^SCENE (\d+)\. (.+)\n', source)
    originals = []
    for i in range(1, len(chunks), 3):
        if int(chunks[i]) == 14:
            continue
        body = chunks[i + 2]
        for block in re.findall('“(.*?)”', body[body.index('나레이션'):], re.S):
            originals.extend(' '.join(x.split()) for x in re.split(r'\n\s*\n', block.strip()) if x.strip())
    c = json.loads((root / '.production/captions_01.json').read_text(encoding='utf-8'))
    final_originals = [x['text'] for x in c if x['line'] < 200]
    if originals != final_originals:
        raise RuntimeError('원문 나레이션 누락 또는 변경')
    gaps = []
    for a, b in zip(c, c[1:]):
        if any(s['type'] == 'anomaly' and a['end'] <= s['start'] < b['start'] for s in p['special_segments']):
            continue
        gaps.append(b['start'] - a['end'])
    if max(gaps) >= 2:
        raise RuntimeError('일반 나레이션 사이 긴 공백')
    record = {'series': p['series'], 'episode': '04', 'scp': '6717', 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(), 'source_preserved_exactly': source_path.read_bytes() == (root / 'source_script_01.txt').read_bytes(), 'original_narration_units': len(originals), 'originals_preserved_in_order': True, 'supplemental_analysis_units': p['selected_supplemental_units'], 'duration_seconds': p['duration_seconds'], 'width': 3840, 'height': 2160, 'fps': 30, 'shots': len(p['shots']), 'unique_shot_images': len({s['image'] for s in p['shots']}), 'voice': p['voice'], 'maximum_normal_narration_spacing_seconds': max(gaps), 'anomaly_voice_scenes': [5, 12], 'anomaly_phrase': "I don't recognize you.", 'final_city_seconds': 2, 'black_transition_seconds': .4, 'final_report_seconds': 4, 'fixed_ending_seconds': 15, 'image_tool': 'built-in image_gen', 'photo_plan': 'prompts/photo_plan_01.json', 'original_vs_creative_adaptation': p['adaptation'], 'codec': 'H.264/AAC', 'encoder': 'h264_nvenc / ffmpeg 7.1 / CQ19 / p6', 'thumbnail': p['deliverables']['thumbnail']}
    if not record['source_preserved_exactly'] or record['shots'] != record['unique_shot_images']:
        raise RuntimeError('원문 파일 또는 이미지 중복 확인 필요')
    record['photo_plan'] = p.get('final_photo_plan', 'prompts/photo_plan_01.json')
    (root / '.production/production_record_01.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print('FIELD FILES 4화 원문과 공백 확인하는 단계 :: ', len(originals), max(gaps), p['duration_seconds'], flush=True)

if stage == 'publish':
    record = json.loads((root / '.production/production_record_01.json').read_text(encoding='utf-8'))
    if record.get('final_verification', {}).get('full_decode_exit_code') != 0:
        raise RuntimeError('완성 영상 전체 디코딩 확인 필요')
    video = root / p['deliverables']['final']
    thumb = root / p['deliverables']['thumbnail']
    if not video.exists() or not thumb.exists() or Image.open(thumb).size != (3840, 2160):
        raise RuntimeError('영상 또는 필수 썸네일 확인 필요')
    length = f'{int(p["duration_seconds"] // 60)}분 {p["duration_seconds"] % 60:.2f}초'
    size = f'{video.stat().st_size / 1000000:.2f} MB'
    title = p['title'] + ' — ' + p['subtitle']
    style = "body{margin:0;background:#0d161b;color:#ecf0ef;font:16px/1.7 'Malgun Gothic',sans-serif}main{max-width:1240px;margin:auto;padding:28px}a{color:#b9dbcc}video,.cover{width:100%;height:auto}.box{background:#182930;padding:20px;margin:24px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}figure{margin:0}figure img{width:100%}figcaption{font-size:14px}"
    header = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + style + '</style></head><body><main>'
    body = header + '<h1>' + html.escape(title) + '</h1><p>' + html.escape(p['tagline']) + '</p><p>' + length + ' · 3840×2160 · 16:9 · 30FPS · H.264/AAC · ' + size + '</p><video controls preload="metadata" poster="' + thumb.name + '" src="' + video.name + '"></video><p><a href="' + video.name + '" download>완성 영상 MP4</a> · <a href="' + thumb.name + '" download>4K 썸네일 PNG</a> · <a href="subtitles_01.srt" download>한국어 자막 SRT</a> · <a href="upload_text_01.txt">유튜브 업로드 정보</a> · <a href="audio_mix_01.mp3">음향 포함 음성</a> · <a href="narration_01.mp3">나레이션</a></p><a href="' + thumb.name + '"><img class="cover" src="' + thumb.name + '"></a>'
    body += '<div class="box">제공 대본의 나레이션 ' + str(record['original_narration_units']) + '개 구절을 전부 유지하고, 같은 남성 음색·+13% 속도·-16Hz로 기존 단서를 분석하는 해설 ' + str(p['selected_supplemental_units']) + '개를 보완했습니다. 밝고 깨끗한 마을에서 시작해 점차 긴장감을 높입니다. 서로 다른 실사풍 정지 장면과 자료 화면을 사용하며 일렁임·워핑·카메라 떨림을 넣지 않았습니다. 원본 생성 이미지를 4K 영상에 맞게 확대했습니다.</div>'
    body += '<div class="box">SCENE 01~07은 SCP-6717의 발견·탐사 기록을 각색했습니다. SCENE 08 이후는 제공 대본의 자체 창작 추가 조사와 미스터리 결말입니다. 내부 형체는 관측 자료의 개략적 실루엣으로만 재현하며 시민들의 정체와 알 내부 존재는 공개하지 않습니다. 지정된 변칙 음성은 SCENE 05와 12에만 사용했습니다. 마지막 도시 화면 2초와 기존 형식의 15초 엔딩을 유지했습니다.</div>'
    body += '<p><a href="../images/gallery_01.html">모든 장면</a> · <a href="../prompts/photo_plan_01.json">내장 image_gen 장면 프롬프트</a> · <a href="../prompts/thumbnail_prompt_01.json">썸네일 프롬프트</a> · <a href="../source_script_01.txt">제공 원문</a> · <a href="../narration_script_01.txt">최종 나레이션</a> · <a href="../credits_01.txt">출처 및 라이선스</a></p></main></body></html>'
    body = body.replace('../prompts/photo_plan_01.json', '../' + p.get('final_photo_plan', 'prompts/photo_plan_01.json'))
    (root / 'exports/00_LATEST.html').write_text(body, encoding='utf-8')
    cards = []
    for shot in p['shots']:
        path = '../' + shot['image']
        cards.append('<figure><a href="' + path + '"><img src="' + path + '" loading="lazy"></a><figcaption>' + str(shot['scene']).zfill(2) + ' · ' + html.escape(shot['name']) + ' · ' + f'{shot["start"]:.2f}–{shot["end"]:.2f}s' + '</figcaption></figure>')
    (root / 'images/gallery_01.html').write_text(header + '<h1>FIELD FILES EP.04 장면</h1><div class="grid">' + ''.join(cards) + '</div></main></body></html>', encoding='utf-8')
    credits = 'SCP: FIELD FILES EP.04 — SCP-6717\n인간을 흉내 내는 마을 / THE TOWN THAT IMITATES HUMANS\n한글 및 영문 명칭은 이번 영상의 제작용 제목입니다.\n\n대본·신규 창작: 주인님 제공 원문\n원작: SCP-6717 — Welcome to [TOWN NAME]\n원작 저작자: Erbeilas\nhttps://scp-wiki.wikidot.com/scp-6717\n공식 저작자·라이선스 자료: https://scp-wiki.wikidot.com/workbench:licensing/p/26\nSCP 로고: Aelanna / far2\n장면 이미지 및 썸네일 배경: 내장 image_gen\n자료 그래픽·정확한 문구·관측 영상 재현·자막·음향·편집: 자체 제작\n나레이션: Microsoft Edge TTS / ko-KR-HyunsuMultilingualNeural / +13% / -16Hz\n지정 변칙 음성: en-US-ChristopherNeural / +0% / -12Hz / SCENE05·12에만 사용\nSCENE08 이후 추가 조사와 마지막 반전은 주인님 제공 창작 내용입니다.\n라이선스: CC BY-SA 3.0\nhttps://creativecommons.org/licenses/by-sa/3.0/\n본 영상 역시 SCP 세계관과 원작의 파생 저작물로서 동일 라이선스로 제공합니다.\n'
    (root / 'credits_01.txt').write_text(credits, encoding='utf-8')
    chapters = []
    for s in p['scenes']:
        seconds = 0 if s['id'] == 1 else round(s['start'])
        chapters.append(f'{seconds // 60:02d}:{seconds % 60:02d} ' + s['title'])
    chapters.append('14:45 기밀 기록 종료')
    upload_title = 'EP.04 SCP 현장 기밀 다큐멘터리 | SCP-6717 인간을 흉내 내는 마을 : 이곳에는 진짜 인간이 없다'
    description = '미국 애리조나 사막 한가운데, 너무나 완벽한 1950년대 마을이 있습니다.\n나무와 새는 모형이고, 같은 얼굴의 주민들은 같은 일과를 반복합니다.\n\n수십 년간 변하지 않았던 마을에 현대적인 복장의 새로운 주민들이 나타납니다. 현장 요원 에단 콜은 그 변화와 중앙 회색 건물의 관계를 조사합니다.\n\n본 영상은 SCP-6717의 원작 기록을 각색한 비공식 창작 다큐멘터리입니다. 2026년 에단 콜의 추가 조사와 마지막 반전은 본 시리즈의 자체 창작입니다.\n\n챕터\n' + '\n'.join(chapters) + '\n\n' + credits + '\n#SCP #SCP6717 #SCPFieldFiles #인간을흉내내는마을 #에단콜 #미스터리 #심리공포 #코즈믹호러\n'
    (root / 'exports/upload_text_01.txt').write_text(upload_title + '\n\n' + description, encoding='utf-8')
    (root / 'exports/00_LATEST.txt').write_text(title + '\n' + length + ' · ' + size + '\n영상: ' + video.name + '\n썸네일: ' + thumb.name + '\n안내: 00_LATEST.html\n', encoding='utf-8')
    print('FIELD FILES 4화 완성 결과물 안내 저장하는 단계 :: ', length, size, flush=True)
