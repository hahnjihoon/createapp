---
name: qwen3-narration
description: "사용자가 지정한 SCP-7179 영상의 고정 나레이터 음색으로 Qwen3 전체 원고를 연속 합성합니다."
---

# Qwen3 고정 나레이션

2026-12-16 주인님은 다운로드 폴더의 `죽은 뒤 도착한 낙원에는 끝이 없습니다 _ SCP-7179.mp4`에 사용된 목소리를 지정했습니다. 영상의 오디오와 `.tools/qwen3_runs/scp7179_narrator_full_03/narration.wav`를 앞·중간·뒤에서 파형 대조해 같은 원본임을 확인했습니다. 이전 VoiceDesign 후보·Ryan·09번 샘플은 기준으로 사용하지 않습니다.

## 고정 설정

- 설정의 유일한 기준은 프로젝트의 `.tools/production/voice_profiles/scp7179_approved_20261216/profile.json`입니다. 옆의 `reference.wav`와 정확한 `reference.txt`도 함께 필요합니다.
- Qwen 모델은 `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, revision `fd4b254389122332181a7c3db7f27e918eec64e3`입니다. 기존 설치 모델의 체크포인트를 임의로 바꾸지 않습니다.
- 기준 음성과 원고를 함께 전달하는 공식 `generate_voice_clone`, `x_vector_only_mode=False`, `non_streaming_mode=True`를 사용합니다.
- 전체 발화 원고를 한 번의 호출로 하나의 연속 WAV로 합성합니다. 화자를 새로 설계하거나 고정 화자 프리셋·MS/Edge 음성을 섞지 않습니다.
- seed `7179393`, temperature `0.6`, subtalker temperature `0.6`, 최대 출력 토큰 `8192`를 사용합니다. 기본값은 프로필에서 읽습니다.
- 원본 합성 후 음성 검출과 파형 보호 구간을 이용해 비음성 구간을 정리합니다. 보존된 발화의 음절·어절을 자르지 않습니다. 제거 구간과 원본·정리된 WAV를 모두 기록합니다.
- 최신 속도 지시는 `atempo=1.15`입니다. 원본 발화의 음높이를 유지하며 15% 빠르게 처리하고 `loudnorm=I=-17:TP=-2:LRA=9`를 적용합니다. 이전 1.05·1.1배 지시는 현재 기본값이 아닙니다.
- 자막에는 `에스씨피 오공삼일` 같은 발음용 철자를 쓰지 않고 `SCP-5031`처럼 정식 식별자를 표시합니다. 발화 원고와 표시 원고를 구분해 실제 발화 시각으로 자막을 맞춥니다.

## 실행

프로젝트 루트에서 실행합니다. Windows 전용 Python은 `.tools/qwen3/Scripts/python.exe`, 다른 운영체제의 가상환경은 `.tools/qwen3/bin/python`입니다. Python 환경에 Qwen3가 설치돼 있으면 같은 CLI를 그 Python으로 실행할 수 있습니다.

```powershell
.\.tools\qwen3\Scripts\python.exe -X utf8 .tools/production/qwen3_narrate_01.py --text-file "발화원고.txt" --output "해당회차/exports/narration.mp3"
```

기준 WAV와 원고의 SHA256이 다르거나 고정된 모델 revision이 없으면 실행을 중단합니다. 다른 모델·음색으로 자동 대체하지 않습니다. 모델은 프로젝트 `.tools/qwen3_models`와 기본 Hugging Face 캐시에서 확인합니다. 서버나 상시 웹 프로그램을 실행하지 않습니다.

비음성 구간 정리는 `.tools/production/qwen3_clean_01.py`가 수행합니다. 프로젝트 `.tools/media` Python 또는 faster-whisper가 설치된 현재 Python을 사용합니다. 의존성 버전은 `.tools/production/qwen3_requirements_01.txt`와 `.tools/production/qwen3_media_requirements_01.txt`를 참고합니다. 요청 없이 기존 환경·서버를 변경하지 않습니다.

## 다른 PC로 옮길 때

공통 실행기·정리 실행기·프로필 JSON·기준 WAV·기준 TXT·이 스킬을 함께 가져옵니다. 작은 고정 기준 WAV는 Git 제외의 예외이며 모델 가중치·가상환경·긴 녹음·완성 영상은 포함하지 않습니다. 기준 파일 없이 모델만 같다는 이유로 같은 음색이 재현된다고 주장하지 않습니다.

다른 PC의 프로젝트 루트에서 `python .tools/production/qwen3_setup_profile_01.py`를 실행하면 해당 사용자 계정의 Codex 스킬에도 같은 설정을 적용합니다. 설치된 Python 환경이나 서버는 변경하지 않습니다.

CPU·GPU와 연산 라이브러리가 다르면 샘플 단위의 동일한 파형은 보장하지 않습니다. 모든 환경에서 같은 기준 음성·모델 revision·합성 매개변수를 사용해야 합니다.

사용 엔진과 실제 검수 범위를 정확히 알립니다. 자동 인식·파형 대조만 수행했다면 직접 청취나 자연스러움을 확인했다고 보고하지 않습니다. 결과물은 파일로 저장하고 링크만 전달하며 요청 없이 브라우저나 재생 창을 열지 않습니다.
