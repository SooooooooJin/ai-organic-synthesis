# SynthEx 실행 기록 — 이마티닙 (Solar Pro 4)

경로 예측 모델 두 가지를 같은 물질에 돌려 비교한 기록이다. 원본 출력은 `raw/synthex/`에 있다.

## 실행 설정

| 항목 | 값 |
|---|---|
| 도구 | SynthEx (submission 브랜치, 커밋 `e4ff392`) |
| LLM | Solar Pro 4 (`solar-pro4`), OpenAI 호환 게이트웨이 경유 |
| 어댑터 | 배포본에 없는 `openai_compatible` 프로바이더를 더해 실행 (`results/aspirin/extra/synthex_gateway_adapter.patch`) |
| 실행한 단계 | strategies, routes |
| 전략 수 | 3 |

## 사용량

| 항목 | 값 |
|---|---|
| LLM 호출 | 19회 |
| 입력 토큰 | 65,918 |
| 출력 토큰 | 290,348 |
| 추론 토큰 | 284,903 |
| 합계 | 356,266 |
| 소요 시간 | strategies 1.7초 · routes 964.2초 |

출력 토큰 290,348 가운데 284,903이 추론 토큰이다. 답변으로 나온 토큰은 약 5,400개다.

## 결과

| 경로 | 단계 수 | 전략 요지 |
|---|---|---|
| 1 | 5 | 팔라듐 촉매 Buchwald–Hartwig C–N 커플링으로 비아릴 아마이드 골격을 만든다 |
| 2 | **0** | Schotten–Baumann 아마이드 결합 후 Suzuki–Miyaura로 헤테로고리를 붙인다 |
| 3 | 4 | 아마이드 결합으로 핵심 골격을 만들고 헤테로고리는 후반에 치환으로 붙인다 |

경로 2는 전략은 나왔으나 단계가 하나도 생성되지 않았다. 이때의 기록은 아래와 같다.

```
"status": "ok", "termination": "model_finished", "steps": []
```

도구는 이 시도를 오류가 아니라 정상 종료로 기록했다. 모델이 분해 단계를 하나도 내놓지
않은 채 답변을 끝낸 것이다. **이 물질을 합성할 수 없다는 판정이 아니다.** 경로가 비어 있다는
사실만 쓰고, 합성 가능 여부에 대한 해석은 쓰지 않는다.

## 출발 물질 이름이 목표 구조와 맞지 않는다

세 전략 모두 벤즈아마이드 쪽 치환기를 "4-(dimethylaminomethyl)"로 적었다. 목표 SMILES에는
그 자리에 4-메틸피페라진-1-일메틸기가 있다(`CN1CCN(CC1)Cc1ccc(...)C(=O)N`). 치환기 이름이
다르고, 붙어 있는 쪽도 아닐린이 아니라 산 쪽이다.

RDKit 부분구조 검색으로 확인한 결과는 아래와 같다.

| 확인한 것 | SMARTS | 결과 |
|---|---|---|
| 4-메틸피페라진-1-일메틸 | `[CH3][N;R]1[CH2][CH2][N;R]([CH2]c2ccccc2)[CH2][CH2]1` | 있음 |
| 다이메틸아미노메틸 | `[CH3][N;!R]([CH3])[CH2]c1ccccc1` | 없음 |
| 피페라진이 아실(산) 쪽에 붙음 | `...[CH2]c2ccc(cc2)[CX3](=O)[NX3]...` | 그렇다 |

다이메틸아미노기를 찾을 때 질소를 고리 밖(`[N;!R]`)으로 묶지 않으면 피페라진의 N-메틸이
걸려 "있음"으로 잘못 나온다. 위 결과는 고리 밖 질소로 한정해 얻은 것이다.

반응 유형(Buchwald–Hartwig, Suzuki–Miyaura, 아마이드 결합)은 이마티닙 합성에서 실제로 쓰이는
유형이다. 전략의 큰 틀은 맞으나 출발 물질의 이름이 목표 구조와 어긋난다.

경로 1과 3의 단계에는 반응 유형(Buchwald–Hartwig, Suzuki–Miyaura, 아마이드 결합, 알킬화)과
조건이 문장으로 적혀 있다. 조건은 "염기성, 극성 비양성자성 용매, 높은 온도"처럼 범주이며
구체적인 시약과 온도 값은 아니다.

## 실행 중에 나온 오류

RDKit이 Solar가 낸 구조를 받지 못한 사례가 반복됐다. 원문은 다음과 같다.

```
Explicit valence for atom # 7 Cl, 2, is greater than permitted
Can't kekulize mol.  Unkekulized atoms: 1 2 3 22 23
Explicit valence for atom # 7 O, 3, is greater than permitted
SMILES Parse Error: syntax error while parsing: *OH
Explicit valence for atom # 7 N, 4, is greater than permitted
```

염소에 결합 2개, 산소에 3개, 질소에 4개를 그린 구조처럼 원자가 규칙을 어긴 SMILES와,
방향족 고리를 케쿨레 구조로 풀지 못하는 구조가 포함됐다. `*OH`는 SMILES 문법에 맞지 않는다.
SynthEx는 이런 제안을 걸러내고 다시 요청하며, 호출 19회와 964초가 걸린 데에는 이 재시도가
들어 있다.

## AiZynthFinder와의 차이

| 구분 | AiZynthFinder | SynthEx (Solar Pro 4) |
|---|---|---|
| 단계 수 | 2 | 4~5 |
| 출발 물질 | ZINC 재고에서 완성 | 재고 확인 없음 (별도 단계에서 수행) |
| 조건 | 모델이 내지 않음 (ASKCOS·Parrot이 담당) | 범주 수준으로 문장에 포함 |
| 근거 | USPTO 반응 템플릿 | 전략을 먼저 세우고 분해 |
| 실패 양상 | 재고 완성 경로 없음 | 구조가 유효하지 않거나 단계가 비어 있음 |

두 도구는 같은 목표 물질에 서로 다른 경로를 냈다. 어느 쪽이 옳은지는 이 프로젝트에서
확인하지 않았다.

## 중단된 지점

`routes` 단계의 계산은 끝났으나, 결과를 `routes.tree.json`으로 저장할 때 멈췄다.

```
synthex: error: 'cp949' codec can't encode character '–' in position 14623
```

Windows 기본 인코딩(cp949)으로 파일을 써서 en dash(–)를 저장하지 못했다. 모델이나 화학의
문제가 아니라 파일 저장 코드의 문제다. `write_text`에 UTF-8을 지정해 고쳤고, 고친 내용은
어댑터 패치 파일에 함께 들어 있다. `routes.json`은 온전해서 트리 파일만 다시 만들었다.

남은 단계(reviewed_routes, analyse, complete)는 실행하지 않았다.
