import hashlib,json,re,subprocess,html,time
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np

base=Path(__file__).resolve().parents[4]
e=base/'scp_document/video/scp_5031_ep14'
out=e/'audio/long03/field_recordings'
out.mkdir(exist_ok=True,parents=True)
items=[
('knife','MarleneAyni',569389),('water','ibiles1',508055),('sizzle','GoatsheadCastle',741620),
('leaf','Kinoton',347557),('footstep','BlondPanda',778499),('paper','breadparticles',657829),
('ceramic','BogumilaMerc',835822),('tray_slide','Planish',729589),('soil','dhallcomposer',696531),
('cloth','Mediasaur',789041),('snap','kyles',637746),('glass','estupe',186348),
('door','Vrymaa',734641),('crayon','KaterinaGalasova',461928),('scrape','magnuswaker',530075)]
for kind,author,index in items:
    file=out/(kind+'.mp3')
    info=file.with_suffix('.json')
    if info.exists() and file.exists():
        continue
    page=f'https://freesound.org/people/{author}/sounds/{index}/'
    try:
        req=Request(page,headers={'User-Agent':'Mozilla/5.0'})
        with urlopen(req,timeout=14) as response:
            text=response.read().decode('utf-8')
        licence=re.search(r'href="(https?://creativecommons.org/publicdomain/zero/1.0/)"',text)
        if not licence:
            raise ValueError('CC0')
        link=re.search(r'https://cdn.freesound.org/previews/\d+/'+str(index)+r'_\d+-hq\.mp3',text)[0]
        name=html.unescape(re.search(r'<title>(.*?)</title>',text,re.S)[1]).strip()
        with urlopen(Request(link,headers={'User-Agent':'Mozilla/5.0'}),timeout=22) as response:
            raw=response.read(16000001)
        assert 500<len(raw)<=16000000
        audio=subprocess.check_output([str(base/'.tools/bin/ffmpeg.exe'),'-v','error','-i','pipe:0','-f','f32le','-ac','1','-ar','24000','pipe:1'],input=raw)
        values=np.frombuffer(audio,'<f4')
        assert np.isfinite(values).all() and abs(values).max()>.001
        seconds=len(values)/24000
        file.write_bytes(raw)
        rec=dict(author=author,url=page,license='CC0 1.0',license_url=licence[1],title=name,
            file=file.relative_to(e).as_posix(),download=link,sha256=hashlib.sha256(raw).hexdigest(),seconds=seconds)
        info.write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8')
        print('현장 효과음의 공개 라이선스와 재생 상태를 확인하는 단계 :: ',kind,round(seconds,2),name,flush=True)
    except Exception as error:
        print('사용 조건이나 다운로드 확인이 필요한 소리를 제외하는 단계 :: ',kind,str(error),flush=True)
    time.sleep(.5)
