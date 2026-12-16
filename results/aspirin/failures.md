# 실패 기록 — 아스피린

## 구분 요약

| 도구 | 구분 | 내용 |
|---|---|---|
| SynthEx | `config_error` | 실제 목표 물질 실행에 필요한 LLM 접근이 없어 실행하지 못함 (아래 첫 항목) |
| AiZynthFinder | 실패 없음 | 경로 64개 중 43개가 재고에서 완성됨. `route_failure`에 해당하지 않음 |
| ASKCOS, Parrot | 실패 없음 | 두 단계 모두 후보 3개를 받음 |
| Yield-BERT, DRFP | 실패 없음 | 숫자는 나왔으나 적용 판정이 "아니오"라 보고 수율은 없음 (모델 오류가 아님) |

`route_failure`는 탐색이 끝났으나 조건에 맞는 경로가 없을 때만 쓴다. 이 물질에서는 경로가 있으므로
쓰지 않았다. SynthEx 미실행은 경로가 없어서가 아니라 실행하지 못한 것이어서 `config_error`로 둔다.

## synthex (config_error)

- 중단 단계: 아스피린 경로 생성
- 시각: 2026-12-17T00:47+09:00
- 구분: `config_error` (설정·자격 증명 문제이며 경로 탐색 실패가 아니다)
- 내용: SynthEx로 아스피린 경로를 생성하려면 Gemini API 키가 필요하다. 보유한 키는 Solar와
  Upstage용이며 SynthEx의 모델 어댑터는 Google Gen AI SDK를 쓰므로 그대로 쓸 수 없다.
  키가 없어 `synthex plan`을 실행하지 못했다.

```
GEMINI_API_KEY=your-key   # .env 에 필요하나 보유한 키가 없다
```

- 대체 값을 만들지 않았다. 오프라인 데모의 모의 응답을 아스피린 결과로 쓰지 않았다.

## synthex 설치·데모 (해결함)

설치와 오프라인 데모는 키 없이 실행된다. 처음에는 두 가지 이유로 실패했고, 원인을 찾아 고친 뒤
데모가 통과했다. 두 가지 모두 Windows에서만 나타난다. 배포본 설명서에도 Windows는 시험하지
않았다고 적혀 있다.

### 1. 가상환경 경로 파일의 인코딩

- 원문 오류:

```
Fatal Python error: init_import_site: Failed to import the site module
UnicodeDecodeError: 'cp949' codec can't decode byte 0xec in position 9: illegal multibyte sequence
```

- 원인: `uv`가 만든 `.venv/Lib/site-packages/_editable_impl_synthex.pth`에 한글이 들어간
  설치 경로가 UTF-8로 적혀 있다. 파이썬은 시작할 때 이 파일을 운영체제 기본 인코딩(cp949)으로
  읽으므로 복호화에 실패한다.
- 조치: 같은 경로를 cp949로 다시 저장했다. 경로 문자열은 바꾸지 않았다.

### 2. 체크포인트 digest 불일치

- 원문 오류:

```
ValueError: checkpoint digest mismatch: strategies.json
```

- 원인: `artifacts.py`가 `sha256(text.encode())`로 digest를 계산한 뒤 `path.write_text(text)`로
  파일을 쓴다. Windows의 텍스트 모드는 `\n`을 `\r\n`으로 바꾸고 인코딩도 cp949를 쓰므로,
  저장된 파일의 바이트가 digest를 계산한 바이트와 달라진다. 다음 단계가 파일을 읽을 때
  digest가 어긋나 멈춘다.
- 조치: digest를 계산한 바이트를 그대로 쓰도록 네 군데를 고쳤다. 고친 내용은
  `extra/synthex_windows_fix.patch`에 있다.
- 결과: 데모가 통과했고 실행 기록도 유효하다.

```
SynthEx offline demo: PASS
completed stages: strategies -> routes -> reviewed_routes -> analyses -> stitched_routes
simulated LLM responses replayed: 5

valid run-manifest-1.0: complete, 5 checkpoint(s)
```

- 주의: 데모의 LLM 응답은 모의 값이다. 이 결과는 설치와 실행 경로가 올바름을 보일 뿐
  아스피린의 예측이 아니다.
