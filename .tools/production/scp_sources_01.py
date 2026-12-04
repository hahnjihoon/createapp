import json
import re
from pathlib import Path

import requests

root = Path(__file__).resolve().parents[2] / "scp_document" / "scp_001"
for url in ["https://scp-wiki.wikidot.com/dr-clef-s-proposal", "https://opengameart.org/content/black-drought"]:
    response = requests.get(url, timeout=20)
    links = re.findall(r'https?://[^\s"<>]+(?:\.webm|\.ogg|\.mp3|\.wav|logo\.png)', response.text)
    cleaned = re.sub(r"<[^>]+>", " ", response.text)
    location = cleaned.find("License(s)")
    print(json.dumps({"url": url, "status": response.status_code, "assets": links, "license": cleaned[location:location + 800] if location >= 0 else ""}, ensure_ascii=False), flush=True)
    if response.status_code == 200 and "opengameart" in url:
        (root / ".production/music_page_01.html").write_text(response.text, encoding="utf-8")
url = "https://scp-wiki.wdfiles.com/local--files/component:theme/logo.png"
response = requests.get(url, timeout=20)
print("로고 파일 확인하는 단계 :: ", response.status_code, response.headers.get("Content-Type"), flush=True)
if response.status_code == 200 and "image" in response.headers.get("Content-Type", ""):
    (root / "references/scp_logo_01.png").write_bytes(response.content)
