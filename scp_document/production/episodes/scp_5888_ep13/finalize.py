import argparse
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('--wait', action='store_true')
options = parser.parse_args()
BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
EXPORTS = EPISODE / 'exports'
WORK = EPISODE / 'work'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
timeline = json.loads((EPISODE / 'timeline/timeline_01.json').read_text(encoding='utf-8'))
credits = json.loads((EPISODE / 'music/credits.json').read_text(encoding='utf-8'))

text = ('세상이 잊어버린 사람 | SCP-5888\n\n'
        '몸에서 오래된 물건을 꺼내는 노인은 한때 왕이었다고 말합니다.\n'
        '수천 년의 기록과 작은 사진 속에서 그가 끝까지 지키려 했던 기억을 따라갑니다.\n\n'
        '#SCP #SCP5888 #추방당한왕 #미스터리 #FIELD_FILES\n\n'
        '원작: SCP-5888 — ItsDenali\nhttps://scp-wiki.wikidot.com/scp-5888\n'
        '원작을 바탕으로 각색한 영상입니다. 원작 및 본 각색: CC BY-SA 3.0\n'
        'https://creativecommons.org/licenses/by-sa/3.0/\n\n'
        '음악: Kevin MacLeod (incompetech.com)\n')
for track in credits:
    text += track['title'] + '\n' + track['license_page'] + '\n'
text += ('음악 라이선스: CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/\n'
         '음원 일부 발췌, 음량 조정 및 페이드 편집을 적용했습니다.\n')
(EXPORTS / 'upload_text_01.txt').write_text(text, encoding='utf-8')
html = '''<!doctype html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>세상이 잊어버린 사람 | SCP-5888</title>
<style>body{margin:0;background:#111;color:#eee;font:18px/1.6 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:24px}video,img{width:100%;height:auto}a{color:#b9d9ff;display:inline-block;margin:8px 20px 8px 0}h1{font-size:28px}pre{white-space:pre-wrap;font:inherit}small{color:#aaa}</style></head>
<body><main><h1>세상이 잊어버린 사람 | SCP-5888</h1>
<video controls preload="metadata" poster="SCP5888_EP13_thumbnail_01.png"><source src="SCP5888_EP13_documentary_01.mp4" type="video/mp4"></video>
<p><a href="SCP5888_EP13_documentary_01.mp4" download>영상 다운로드</a><a href="SCP5888_EP13_subtitles_01.srt" download>자막 SRT</a><a href="SCP5888_narration_01.mp3" download>나레이션 MP3</a><a href="SCP5888_EP13_thumbnail_01.png" download>썸네일 1 PNG</a><a href="SCP5888_EP13_thumbnail_02.png" download>썸네일 2 PNG</a><a href="SCP5888_EP13_thumbnail_03.png" download>썸네일 3 PNG</a><a href="upload_text_01.txt" download>업로드 문구</a></p>
<details><summary>썸네일 PNG 3안</summary><img src="SCP5888_EP13_thumbnail_01.png" alt="썸네일 1안 얼굴 클로즈업" loading="lazy"><img src="SCP5888_EP13_thumbnail_02.png" alt="썸네일 2안 상반신" loading="lazy"><img src="SCP5888_EP13_thumbnail_03.png" alt="썸네일 3안 측면 클로즈업" loading="lazy"></details>
<p><small>3840×2160 · 30FPS · 원래 발화 속도 · ''' + f"{int(timeline['duration']) // 60}분 {int(timeline['duration']) % 60:02}초" + '''</small></p>
<details><summary>원작 및 음악 크레딧</summary><pre>''' + text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') + '''</pre></details>
</main></body></html>'''
(EXPORTS / '00_LATEST.html').write_text(html, encoding='utf-8')

while True:
    pending = [shot['id'] for shot in timeline['shots'] if not (WORK / 'segments' / (shot['id'] + '.complete.json')).exists()]
    if not pending:
        break
    if not options.wait:
        raise RuntimeError(('본편 인코딩 완료가 필요합니다', pending))
    print('본편의 모든 컷 저장을 기다리는 단계 :: ', len(pending), pending[0], flush=True)
    time.sleep(30)
assert shutil.disk_usage(EPISODE).free > 25 * 1024 ** 3
manifest = json.loads((EPISODE / 'script/image_manifest.json').read_text(encoding='utf-8'))
assert len(manifest) == 160 and all(item['status'] == 'reviewed' for item in manifest)
subtitle_hash = hashlib.sha256((EXPORTS / 'SCP5888_EP13_subtitles_01.ass').read_bytes()).hexdigest()
for shot in timeline['shots']:
    checkpoint = json.loads((WORK / 'segments' / (shot['id'] + '.complete.json')).read_text(encoding='utf-8'))
    assert checkpoint == {'image_sha256': hashlib.sha256(Path(shot['image']).read_bytes()).hexdigest(),
                          'first': shot['first'], 'last': shot['last'], 'caption_sha256': subtitle_hash}

ending = Image.new('RGB', (3840, 2160), 'black')
draw = ImageDraw.Draw(ending)
font_path = 'C:/Windows/Fonts/malgunbd.ttf'
rows = [('SCP: FIELD FILES', 100, 390), ('SCP-5888', 280, 610), ('PARIAH KING', 112, 950),
        ('OBJECT CLASS: EUCLID', 95, 1170), ('기밀 기록 종료', 115, 1370),
        ('SECURE. CONTAIN. PROTECT.', 72, 1650), ('확보. 격리. 보호.', 72, 1780)]
for label, size, top in rows:
    font = ImageFont.truetype(font_path, size)
    width = draw.textlength(label, font=font)
    left = (3840 - width) / 2
    if label.startswith('OBJECT CLASS:'):
        prefix = 'OBJECT CLASS: '
        draw.text((left, top), prefix, font=font, fill='white')
        draw.text((left + draw.textlength(prefix, font=font), top), 'EUCLID', font=font, fill=(184, 151, 84))
    else:
        draw.text((left, top), label, font=font, fill='white')
ending_png = WORK / 'ending_card.png'
ending.save(ending_png)
ending_clip = WORK / 'segments/ending.mp4'
command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-filter_threads', '2',
           '-i', str(ending_png), '-vf', 'loop=loop=449:size=1:start=0,settb=expr=1/30,setpts=N,fps=30,fade=t=in:st=0:d=2,fade=t=out:st=13:d=2,format=yuv420p',
           '-frames:v', '450', '-an', '-c:v', 'h264_nvenc', '-preset', 'p4', '-tune', 'hq', '-rc', 'vbr', '-cq', '20',
           '-b:v', '12M', '-maxrate', '20M', '-bufsize', '24M', '-spatial-aq', '1', '-aq-strength', '8',
           '-g', '60', '-r', '30', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-colorspace', 'bt709', '-video_track_timescale', '15360', '-movflags', '+faststart', str(ending_clip)]
with (WORK / 'ending_encode.log').open('w', encoding='utf-8') as log:
    subprocess.run(command, stdout=log, stderr=log, check=True)
print('고정 엔딩 15초를 저장하는 단계 :: ', ending_clip, flush=True)
concat = WORK / 'concat_final.txt'
paths = [WORK / 'segments' / (shot['id'] + '.mp4') for shot in timeline['shots']] + [ending_clip]
assert all("'" not in path.as_posix() for path in paths)
concat.write_text(''.join("file '" + path.as_posix() + "'\n" for path in paths), encoding='utf-8')
mix = json.loads((EPISODE / 'audio/soundscape_02.json').read_text(encoding='utf-8'))
assert mix['voice_gain_changed'] is False and mix['voice_tempo_factor'] == 1.0 and not mix['voice_cut']
assert mix['mix_peak_dbfs'] <= -1.29
final = EXPORTS / 'SCP5888_EP13_documentary_01.mp4'
temporary = WORK / 'final_mux.part.mp4'
command = [str(FFMPEG), '-nostdin', '-y', '-v', 'warning', '-threads', '2', '-f', 'concat', '-safe', '0', '-i', str(concat),
           '-i', str(WORK / 'final_mix_02.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', str(timeline['duration']),
           '-metadata', 'title=세상이 잊어버린 사람 | SCP-5888', '-movflags', '+faststart', str(temporary)]
with (WORK / 'final_mux.log').open('w', encoding='utf-8') as log:
    subprocess.run(command, stdout=log, stderr=log, check=True)
temporary.replace(final)
with final.open('rb') as file:
    final_hash = hashlib.file_digest(file, 'sha256').hexdigest()
(WORK / 'final_mux_complete.json').write_text(json.dumps({'file': str(final), 'bytes': final.stat().st_size,
    'sha256': final_hash, 'frames': timeline['total_frames'],
    'duration': timeline['duration'], 'audio_mix': 'final_mix_02.wav'}, indent=2), encoding='utf-8')
print('완성 영상과 업로드 자료를 저장하는 단계 :: ', final, final.stat().st_size, flush=True)
