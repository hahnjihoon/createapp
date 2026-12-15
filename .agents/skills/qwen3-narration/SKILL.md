---
name: qwen3-narration
description: "이 저장소의 로컬 Qwen3-TTS로 주인님이 제공한 한국어 나레이션을 합성합니다. 음성 제작과 설정 초기화 요청에 사용합니다."
---

# Qwen3 한국어 음성 합성

저장소 루트에서 실행하며 `AGENTS.md`의 최신 음성 기준을 적용합니다. 서버 없이 로컬 CLI를 직접 실행합니다.

## 초기화된 제작 기준

- 2026-12-15 주인님 지시로 기존 음색·복제 참조·누적 프롬프트·고정 seed·개별 합성 조정값을 신규 제작 기준에서 모두 해제했습니다. 과거 생성 기록과 음성은 활성 기준으로 재사용하지 않습니다.
- 주인님이 발화 대본을 제공하시기 전에는 원고·샘플·음성을 임의로 만들거나 합성하지 않습니다.
- 음색 지시는 `60대 남성의 중후하고 진지한 다큐멘터리 나레이션입니다. 노인 느낌이 과하지 않은 자연스러운 중저음으로 차분하고 또렷하게 읽습니다.`입니다. 이 문구를 공통 실행 코드·공통 설정·실제 VoiceDesign의 `instruct`에 동일하게 사용합니다.
- 기본 모델은 `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`입니다. 공식 `generate_voice_design` 경로와 모델 기본 합성 매개변수를 사용하며 과거 화자 임베딩이나 내부 스타일 토큰을 자동으로 불러오지 않습니다.
- 주인님이 새 기준 음성을 지정하신 경우에만 기준 WAV와 정확한 원고를 함께 지정해 `Qwen/Qwen3-TTS-12Hz-1.7B-Base`의 공식 `generate_voice_clone` 경로를 사용합니다. 화자 임베딩만 사용하는 복제로 전환하지 않습니다.
- 제공 원문은 보존하고 전체 발화 원고를 한 번에 연속 합성합니다. 문장별 합성 음성을 이어 붙이거나 합성 후 속도·음높이를 조정하지 않습니다.

## 실행 환경과 출력

- Python: `.tools/qwen3/Scripts/python.exe`
- 실행 파일: `.tools/production/qwen3_narrate_01.py`
- 모델 캐시: `.tools/qwen3_models`
- 원본 WAV·실제 원고·생성 기록: `.tools/qwen3_runs/<출력 MP3 이름>/`
- MP3: 44.1kHz·스테레오·192kbps·ID3v2.3
- `--device auto`는 CUDA 사용 가능 여부에 따라 GPU와 CPU를 선택합니다. 기존 가상환경·의존성·서버를 변경하지 않습니다.

대본을 받은 뒤 실행합니다.

```powershell
.\.tools\qwen3\Scripts\python.exe -X utf8 .tools/production/qwen3_narrate_01.py --text-file "주인님이 제공한 원고.txt" --output "해당회차/exports/narration.mp3"
```

새 기준 음성을 지정받은 경우에만 `--reference-audio "기준.wav" --reference-text "기준원고.txt"`를 함께 추가합니다. 사용 엔진과 실제 검수 범위를 정확히 알리고 자동 검사만으로 직접 청취나 음색 일관성을 확인했다고 보고하지 않습니다. 기존 완성물을 임의로 교체하지 않습니다.
