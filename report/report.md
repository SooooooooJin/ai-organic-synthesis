# 프로프라놀롤 합성 보고서

## 요약

- 합성 경로: 에피클로로히드린과 1-나프톨로 1-나프틸 글리시딜 에터를 만든 뒤, 이소프로필아민으로 개환하여 프로프라놀롤을 얻는 2단계 경로다.
- 합성 조건: 1단계 채택 조건은 ASKCOS 최상위 순위 후보로 DMF, 수소화나트륨, 18.13°C이며, Parrot 최상위 후보는 물과 수산화나트륨이다. 2단계 채택 조건은 ASKCOS 최상위 순위 후보로 이소프로판올, 56.46°C이며, Parrot 최상위 후보도 이소프로판올이다.
- 산출율(수율): 두 모델 모두 반응 유형이 학습 범위 밖이어서 단계 수율을 예측하지 못했다.

## 1. 선택한 물질과 이유

프로프라놀롤은 수업에서 다룬 물질이며, 파이프라인이 수업 예시와 같은 판정을 내리는지 확인하는 기준 물질이다.

## 2. 합성 경로

AiZynthFinder로 목표 SMILES `CC(C)NCC(O)COc1cccc2ccccc12`에 대해 USPTO 정책, ZINC 재고, 반복 300회, 시간 제한 60초로 탐색했다. 기본 설정 탐색에서는 재고에서 완성되는 다단계 경로가 12건 확인되었고, 최상위 경로는 1단계였다. 채택 경로는 에피클로로히드린 재고 기록 1건(공급자 카탈로그 기록, Sigma-Aldrich 45340)을 추가한 탐색의 결과다.

![그림 1: 합성 경로](figures/fig1_route.png)

**표 1: 합성 경로 단계**

| 단계 | 반응 | 반응 유형 | 반응물 | 생성물 | 정책 확률 | 재고 |
|---|---|---|---|---|---|---|
| 1 | 에피클로로히드린 + 1-나프톨 → 1-나프틸 글리시딜 에터 | 에피클로로히드린을 이용한 글리시딜 아릴 에터 형성 | 에피클로로히드린, 1-나프톨 | 1-나프틸 글리시딜 에터 | 0.8419 | 에피클로로히드린: 공급자 카탈로그 기록(Sigma-Aldrich 45340); 1-나프톨: ZINC |
| 2 | 1-나프틸 글리시딜 에터 + 이소프로필아민 → 프로프라놀롤 | 말단 에폭사이드의 아민 개환 | 1-나프틸 글리시딜 에터, 이소프로필아민 | 프로프라놀롤 | 0.3531 | 1-나프틸 글리시딜 에터: 앞 단계 생성물; 이소프로필아민: ZINC |

채택 경로는 재고에서 완성되고 2단계 이상이며 가지가 갈라지지 않는 경로 중 순위가 가장 앞선 것이다. 정책 확률은 수율이 아니다.

## 3. 합성 조건

각 단계의 반응 SMILES를 ASKCOS context_recommender와 Parrot에 입력하여 상위 3개 조건 후보를 얻었다. 두 모델의 점수는 서로 비교하지 않는다.

### 1단계: 에피클로로히드린을 이용한 글리시딜 아릴 에터 형성

ASKCOS 후보와 Parrot 후보를 표 2에 함께 적었다. 온도는 켈빈 값으로 받았으며 °C = K − 273.15로 환산했다.

**표 2: 1단계 조건 후보**

| 모델 | 순위 | 성분 | 온도(°C) | 점수 | 검토 |
|---|---|---|---|---|---|
| ASKCOS | 1 | DMF, 물, 수소화나트륨 | 17.40 | 0.01203 | 수소화물과 물이 한 후보에 있다. 수소화물이 물과 반응해 H2를 내며 소모된다. |
| ASKCOS | 2 | DMF, 수소화나트륨 | 18.13 | 0.01162 | 충돌 없음 |
| ASKCOS | 3 | 물, 수산화나트륨 | 38.92 | 0.00930 | 충돌 없음 |
| Parrot | 1 | 용매: 물, 시약: 수산화나트륨 | — | −1.5778 | 충돌 확인 안 됨 |
| Parrot | 2 | 용매: 아세톤, 시약: 탄산칼륨 | — | −2.1181 | 충돌 확인 안 됨 |
| Parrot | 3 | 용매: 2-뷰타논, 시약: 탄산칼륨 | — | −2.4582 | 충돌 확인 안 됨 |

Parrot은 온도를 예측하지 않는다. Parrot 점수는 빔 서치 순위 점수이며 수율이 아니다. ASKCOS 점수는 시약 점수의 곱이며 수율이 아니다.

자동 검사는 ASKCOS 1순위 후보의 NaH와 물 조합만 충돌로 표시했다. Parrot 후보에 대해서는 성분을 직접 확인하지 못해 "충돌 확인 안 됨"으로 둔다. 결론의 채택 조건은 단계마다 충돌이 없는 ASKCOS 최상위 순위 후보로 하고 그 온도를 함께 쓴다. 1단계 채택 조건은 ASKCOS 2순위 후보인 DMF, 수소화나트륨, 18.13°C다.

![그림 2: 합성 조건](figures/fig2_conditions.png)

### 2단계: 말단 에폭사이드의 아민 개환

**표 3: 2단계 조건 후보**

| 모델 | 순위 | 성분 | 온도(°C) | 점수 | 검토 |
|---|---|---|---|---|---|
| ASKCOS | 1 | 이소프로판올 | 56.46 | 0.18382 | 충돌 없음 |
| ASKCOS | 2 | 메탄올 | 45.73 | 0.17717 | 충돌 없음 |
| ASKCOS | 3 | 에탄올 | 56.75 | 0.09079 | 충돌 없음 |
| Parrot | 1 | 용매: 이소프로판올 | — | −0.7258 | 충돌 확인 안 됨 |
| Parrot | 2 | 용매: 메탄올 | — | −1.666 | 충돌 확인 안 됨 |
| Parrot | 3 | 용매: tert-뷰탄올 | — | −2.5224 | 충돌 확인 안 됨 |

2단계 채택 조건은 ASKCOS 1순위 후보인 이소프로판올, 56.46°C다. ASKCOS 1순위와 Parrot 1순위 모두 이소프로판올을 찾는다.

## 4. 산출율(수율)

각 단계의 반응 SMILES를 Yield-BERT와 DRFP + 랜덤 포레스트에 입력하여 원시 출력을 얻었다.

**표 4: 단계별 수율 예측**

| 단계 | Yield-BERT 원시(%) | DRFP 원시(%) | DRFP 나무 간 표준편차(%p) | Yield-BERT 적용 | DRFP 적용 | 보고 수율 |
|---|---|---|---|---|---|---|
| 1 | 12.36 | 39.65 | 32.70 | 아니오 | 아니오 | 예측하지 못함 |
| 2 | 25.03 | 31.81 | 31.76 | 아니오 | 아니오 | 예측하지 못함 |

적용 판정은 두 항목을 모두 살핀다. (1) 반응 유형이 학습 범위 안에 있는가. (2) 입력 구성이 학습 입력과 같은가. 둘 다 "예"일 때만 수율로 보고한다. Yield-BERT는 Buchwald–Hartwig 커플링만 학습했고, DRFP는 AstraZeneca ELN 자료에서 학습했다. 두 단계 모두 에터 형성과 에폭사이드 개환 반응으로 학습 범위 밖이므로 적용 판정은 "아니오"다. 따라서 원시 수치는 진단값으로만 두고, 보고 수율은 "예측하지 못함"이다.

![그림 3: Yield-BERT 대조 성능](figures/fig3_yieldbert.png)

대조 결과는 표 6에 함께 적는다.

## 5. 합성 실험에 대한 결론

단계별 채택 조건과 수율 예측을 표 5에 함께 적는다. 채택 조건은 예측 후보이며 실험으로 확인한 조건이 아니다.

**표 5: 단계별 채택 조건과 수율**

| 단계 | 반응 | 채택 조건(ASKCOS) | Parrot 최상위 후보 | 수율 |
|---|---|---|---|---|
| 1 | 에피클로로히드린을 이용한 글리시딜 아릴 에터 형성 | DMF, 수소화나트륨, 18.13°C | 물, 수산화나트륨 | 예측하지 못함 |
| 2 | 말단 에폭사이드의 아민 개환 | 이소프로판올, 56.46°C | 이소프로판올 | 예측하지 못함 |

수율 예측이 적용되지 않아 전체 수율은 계산하지 않는다.

## 6. 모델의 성능과 한계

### 사용하지 못한 출력과 이유

- 템플릿 분류 라벨: 채택 경로의 템플릿 분류 라벨이 "0.0 Unrecognized"였다. 이 라벨을 반응 유형으로 사용하지 않고, 확인된 반응 유형 이름을 쓴다. 1단계는 에피클로로히드린을 이용한 글리시딜 아릴 에터 형성, 2단계는 말단 에폭사이드의 아민 개환이다.
- 수율 예측: 두 모델 모두 반응 유형이 학습 범위(아릴 할라이드와 아민의 C–N 커플링) 밖이어서 단계 수율을 예측하지 못했다. Yield-BERT의 원시 수치(1단계 12.36%, 2단계 25.03%)와 DRFP의 원시 수치(1단계 39.65%, 2단계 31.81%)는 진단값으로만 사용한다.

### 평가 성능

Yield-BERT의 학습 범위 안 대조 3건 성능과 DRFP의 시험 성능을 표 6에 함께 적는다.

**표 6: 모델 평가 성능**

| 모델 | 항목 | 값 |
|---|---|---|
| Yield-BERT | 대조 A: 실측 / 예측 / 절대 오차(%p) | 73.14 / 83.52 / 10.39 |
| Yield-BERT | 대조 B: 실측 / 예측 / 절대 오차(%p) | 57.55 / 52.44 / 5.11 |
| Yield-BERT | 대조 C: 실측 / 예측 / 절대 오차(%p) | 27.05 / 56.70 / 29.66 |
| Yield-BERT | 순위가 뒤바뀐 쌍 | B–C |
| DRFP + 랜덤 포레스트 | 시험 반응 수 | 225 |
| DRFP + 랜덤 포레스트 | MAE(%p) | 20.80 |
| DRFP + 랜덤 포레스트 | R² | 0.2315 |
| DRFP + 랜덤 포레스트 | 평균 예측 기준 MAE(%p) | 26.36 |

### 수업 예시와 다른 점

세 가지 차이는 아래와 같다. 원인은 확인하지 않았다.

(1) ZINC 재고만으로도 다단계 경로가 나왔다. 기본 설정(USPTO 정책, ZINC 재고)에서 수업 예시에는 재고에서 완성되는 다단계 경로가 없었으나, 이번 실행에서는 12건이 확인되었다. 최상위 경로는 예시와 같이 1단계였다. 따라서 재고를 보충해야만 2단계 경로가 나오는 것은 아니다. 채택 경로는 에피클로로히드린 재고 기록 1건(수업 예시의 기록)을 추가한 탐색의 결과다.

(2) 정책 확률이 예시와 다르다. 1단계 정책 확률은 이번 실행 0.8419, 예시 0.8881이고, 2단계 정책 확률은 이번 실행 0.3531, 예시 0.2254다. 단계 반응 SMILES는 예시와 같다. 설정 차이: 예시는 USPTO 0.8과 수업 RDKit 템플릿 0.2를 섞은 정책이고, 이번 실행은 USPTO 정책만 썼다. 정책 확률은 수율이 아니다.

![그림 4: 정책 확률 비교](figures/fig4_policy.png)

1단계 확률은 예시보다 낮아지고 2단계 확률은 예시보다 높아졌다. 어느 단계에서 오르고 내렸는지만 살핀다. 원인은 확인하지 않았다.

(3) 템플릿 분류가 "Unrecognized"로 나온다. 공개 템플릿 파일로 실행한 결과 채택 경로의 템플릿 분류 라벨이 "0.0 Unrecognized"였다. 이 라벨을 반응 유형으로 사용하지 않고 확인된 반응 유형 이름을 사용한다.

### 기타 한계

- ASKCOS 1순위 후보(1단계)의 NaH와 물 조합은 수소화물이 물과 반응해 H2를 내며 소모되므로 채택하지 않았다.
- Parrot 후보의 충돌 여부는 직접 확인하지 못한 항목이 있어 "충돌 확인 안 됨"으로 두었다.
- 경로 점수와 정책 확률은 수율이 아니다. 템플릿 분류 라벨은 실제 반응과 다를 수 있다. 재고 기록은 구매 가능을 뜻하지 않는다.

## 7. 사용한 모델과 설정

여섯 모델의 저장소, 버전, 설정, 실행 여부를 표 7에 함께 적는다.

**표 7: 사용한 모델과 설정**

| 역할 | 모델 | 저장소 | 버전 또는 커밋 | 설정 | 실행 여부 |
|---|---|---|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder | 4.4.1 | USPTO 정책, ZINC + documented_catalog 재고, 반복 300회, 시간 제한 60초 | 실행함 |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission | e4ff392ef0e9bdd58799922444901d6e76e5e6fd | — | 실행하지 않음 (키와 비용이 드는 LLM 호출 필요, 오프라인 데모는 시뮬레이션 응답) |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender | d3422bf7681d6dd62abec214ac2ddbb319d6031f | v2 FP 모델, POST /api/v2/condition/FP, conda Python 3.8.17, tensorflow-cpu 2.7.4, rdkit 2020.09.5 (Docker 미사용) | 실행함 |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot | 0fb2325567e21011589641544e32427c8244e2a9 | configs/config_inference_use_uspto.yaml, 온도 미예측 | 실행함 |
| 산출율 | Yield-BERT (rxn_yields) | https://github.com/rxn4chemistry/rxn_yields | d9e6b87ce1b881978490d68bfc00021e3b48127a | checkpoint-1730-epoch-10, Buchwald-Hartwig coupling 학습 | 실행함 |
| 산출율 | DRFP | https://github.com/reymond-group/drfp | 0.3.7 | random forest 회귀, 2048비트 지문, 나무 1000그루 | 실행함 |

이 보고서의 작성 모델과 하네스, 설정은 다음과 같다.

| 항목 | 값 |
|---|---|
| 작성 모델 | solar-pro4 (Solar Pro 4) |
| 하네스 | OpenCode |
| reasoning_effort | max |
| 요청 max_tokens | 32000 |
| context | 524288 (512K) |
| 출력 한도 | 131072 (128K) |

추론을 반드시 켠다. `reasoning_effort`를 `max`로 두었으며, OpenCode 설정의 `provider.aimy.models.solar-pro4.options.reasoningEffort`에 지정한다. 이 값이 요청의 `reasoning_effort`로 전달된다. 요청 `max_tokens`는 32000으로 OpenCode가 고정해 보내며, 추론 토큰이 이 한도를 답변과 나눠 쓴다. `max_tokens`를 줄이면 추론만 하고 답변이 비어 나올 수 있어 줄이지 않는다.

## 8. 추가 분석

추가 분석은 하지 않았다.

## 부록

### 재현 방법

1. AiZynthFinder 탐색: `python skill/synthesis-report/scripts/run_aizynth.py --dir results/propranolol --config <config.yml> --catalog <보충 재고.json>` (AiZynthFinder 환경의 Python으로 실행)
2. 조건·수율 모델 실행: `python skill/synthesis-report/scripts/run_models.py --dir results/propranolol --models-root <모델 폴더>`
3. 버전 기록: `raw/model_versions.json`을 직접 작성
4. 취합: `python skill/synthesis-report/scripts/collect_results.py --dir results/propranolol`
5. 그림: `python skill/synthesis-report/scripts/make_figures.py --dir results/propranolol --out report/figures`
6. 보고서 작성: Solar Pro 4, OpenCode, reasoning_effort max, 요청 max_tokens 32000
7. 수치 검사: `python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/propranolol`
8. docx 변환: skill/synthesis-report/scripts/md_to_docx.py report/report.md report/report.docx

### 용어집

- **정책 확률**: AiZynthFinder가 각 단계에 할당한 확장 정책의 점수. 수율이 아니다.
- **ASKCOS 점수**: 시약 점수의 곱. 수율이 아니다.
- **Parrot 점수**: 빔 서치 순위 점수. 수율이 아니다.
- **적용 판정**: 수율 모델이 해당 반응의 수율을 예측할 수 있는지 판단하는 기준. 반응 유형이 학습 범위 안이고 입력 구성이 학습 입력과 같을 때 "예"로 판정한다.
- **SMARTS**: 분자 구조를 표현하는 선형 표기법. 반응 규칙을 나타낼 때 쓴다.
