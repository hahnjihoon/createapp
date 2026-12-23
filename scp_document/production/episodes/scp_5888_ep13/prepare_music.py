import hashlib
import json
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[4]
EPISODE = BASE / 'scp_document/video/scp_5888_ep13'
FFMPEG = BASE / '.tools/bin/ffmpeg.exe'
tracks = [('Long Note Two', 'USUAN1100420', 'discovery and uncertain records'),
          ('Clean Soul', 'USUAN1300033', 'community and historical lives'),
          ('Blue Feather', 'USUAN1100524', 'photographs and loss'),
          ('The Dread', 'USUAN1100048', 'war and vanished civilization'),
          ('Almost in F', 'USUAN1100394', 'belief and quiet hope')]
records = []
for title, isrc, purpose in tracks:
    source = 'https://incompetech.com/music/royalty-free/mp3-royaltyfree/' + urllib.parse.quote(title) + '.mp3'
    destination = EPISODE / 'music' / (title.replace(' ', '_').lower() + '.mp3')
    if not destination.exists():
        print('장면 분위기에 맞는 허가 음원을 받는 단계 :: ', title, flush=True)
        request = urllib.request.Request(source, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(request, timeout=90) as response, destination.with_suffix('.part').open('wb') as output:
            while block := response.read(1024 * 1024):
                output.write(block)
        destination.with_suffix('.part').replace(destination)
    report_path = destination.with_suffix('.loudness.json')
    if report_path.exists():
        measurement = json.loads(report_path.read_text(encoding='utf-8'))
    else:
        analysis = subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(destination), '-af',
                                   'loudnorm=I=-28:TP=-3:LRA=12:print_format=json', '-f', 'null', 'NUL'],
                                  capture_output=True, text=True, encoding='utf-8', check=True)
        measurement = json.loads(analysis.stderr[analysis.stderr.rfind('{'):analysis.stderr.rfind('}') + 1])
        report_path.write_text(json.dumps(measurement, indent=2), encoding='utf-8')
    records.append({'title': title, 'author': 'Kevin MacLeod', 'source': source,
                    'license_page': 'https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=' + isrc,
                    'license': 'CC BY 4.0', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
                    'license_verified': '2026-12-22', 'file': str(destination.relative_to(EPISODE)),
                    'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'purpose': purpose,
                    'measurement': measurement, 'use_changes': 'excerpts, quiet level adjustment, music fades and crossfades'})
    (EPISODE / 'music/credits.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    print('음원 출처와 측정 음량을 보존하는 단계 :: ', title, measurement['input_i'], flush=True)
