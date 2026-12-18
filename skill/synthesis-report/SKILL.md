---
name: synthesis-report
description: 물질 이름과 SMILES가 주어지면 합성 경로·반응 조건·수율 예측 모델을 실행하고, 그 결과만 근거로 구조 이미지가 들어간 합성 보고서(한국어, 20쪽 이하)를 작성한다. 약물의 합성 경로 예측, 조건·수율 모델 결과 정리, 합성 보고서 작성이 필요할 때 사용한다.
---

# 버전 기록

| 버전 | 바꾼 이유 |
|---|---|
| v0.1 (2026-11-25) | 예시 skill을 바탕으로 실행 스크립트, ASKCOS 직접 실행, 후보 채택 규칙, 실패 구분을 반영 |
| v0.2 (2026-11-26) | 보고서 작성 주체(Solar Pro 4)와 역할 구분을 명시 |
| v0.3 (2026-11-26) | AiZynthFinder 실행 스크립트와 설치 방법 반영 |
| v0.4 (2026-11-26) | extra/report_notes.md 의 항목을 보고서에 반드시 넣도록 규칙 추가 |
| v0.5 (2026-11-26) | 첫 생성에서 예시 보고서를 읽고 옮겨 써서, 읽을 수 있는 파일을 제한 |
| v0.6 (2026-12-16) | 첫 보고서가 추론을 끈 채로 생성된 것을 확인해, 모델 설정(추론 수준)을 고정하고 보고서에 기록하도록 추가. 보이지 않는 문자 검사와 켈빈 환산 검사를 반영 |
| v0.7 (2026-12-16) | 추론 수준을 교수님이 돌리는 설정과 맞춰 `max`로 고정. Solar Mini 4.5가 막힌 사유를 정확히 기록 |
| v0.8 (2026-12-16) | 재생성본이 결과 폴더의 파일 이름을 본문에 쓰고("report_notes.md"), 규칙을 지켰다는 문장("처음 나올 때 한 번 썼다")을 넣어서 두 금지 규칙을 명확히 하고 8절 형식을 정함 |
| v0.9 (2026-12-16) | v0.8 재생성본이 여전히 값의 출처(`summary.json`의 키)를 본문에 쓰고 8절을 비워 두어, 출처 금지를 따로 규칙으로 세우고 8절 문장을 그대로 지정 |
| v1.0 (2026-12-16) | 발견한 수치를 분석하는 그림이 없어서, 정책 확률 비교 그림(그림 4)을 만들어 6절에 넣도록 추가 |
| v1.1 (2026-12-16) | 재생성본이 `extra/` 메모의 지시문 말투("~라고 쓰지 않는다")와 그림·표를 가리키는 문장을 그대로 옮겨서, 두 가지를 금지 규칙으로 추가 |
| v1.2 (2026-12-16) | 산문 규칙만으로는 같은 위반이 반복돼, `check_numbers.py`에 문체 검사를 넣어 기계로 잡고 0이 될 때까지 고치게 함 |
| v1.3 (2026-12-16) | 위반의 뿌리가 `extra/report_notes.md` 의 지시문 말투여서, 그 파일을 사실 서술로 다시 씀(원본은 report_notes_original.md). 그 과정에서 보고서의 다단계 경로 건수가 틀린 것을 찾아 12건으로 바로잡음 |
| v1.4 (2026-12-16) | 프로프라놀롤 외의 물질에서 모든 단계가 `unclassified`로 나와, 아마이드 결합과 아릴 아미화의 정방향 규칙을 `CLASSES`에 더하고 규칙을 넓히는 절차를 적음 |
| v1.5 (2026-12-17) | 그림 1에서 긴 화학명이 칸을 넘어가 글자가 겹쳐, 공백이 없는 이름도 글자 단위로 줄바꿈하고 설명 칸 높이를 줄 수에 맞춰 정하도록 고침 |
| v1.6 (2026-12-17) | 성분 충돌 검사가 ASKCOS의 수소화물·물 한 가지뿐이고 채택 여부가 기록되지 않아, 검사를 Parrot까지 넓히고 강산·염기와 유기금속 규칙을 더하며 `adoption` 칸과 `extra/condition_review.md`를 둠 |
| v1.7 (2026-12-17) | 단계마다 수율 불통과 이유가 다른데(이마티닙 1단계는 유형, 2단계는 조건 성분) 첫 단계 이유만 저장돼 2단계 이유가 사라져, 두 확인을 단계별로 저장하고 `yields.csv`에 칸을 더함. 취합에 RDKit이 필요해짐 |
| v1.8 (2026-12-17) | 물질을 고른 이유가 입력에 없어 보고서 1절이 한 줄로 끝나서, `input.json`의 `selection_reason`을 필수 입력으로 두고 1절이 그것을 근거로 쓰게 함. README.md를 추가해 재현 환경과 실행 순서를 적음 |
| v1.9 (2026-12-17) | `summary.json`의 `yields.reasons`가 첫 단계 이유만 담아 뒤 단계의 이유가 사라져서, 단계별 `reasons_by_step`으로 바꿈. 보고서 4절은 단계마다 그 단계의 이유를 쓴다 |
| v2.0 (2026-12-17) | 파클리탁셀이 경로 없이 끝나 조건·수율 모델에 넣을 입력이 없었는데 그때의 절차가 없어서, 경로가 없는 물질을 다루는 규칙을 실패 절에 더함 |
| v2.1 (2026-12-17) | SynthEx 절에 배포본 수정 사실, 실행 명령, 추론 수준을 적음. medium 과 high 를 비교해 `route_thinking_level`을 `medium`으로 고정함(high 는 6배 비싸고 결과가 나아지지 않았다) |
| v2.2 (2026-12-18) | 6절의 근거가 물질마다 흩어진 메모에만 있어 보고서를 쓸 때 빠질 수 있어서, 확인된 사실과 기록 위치를 한 표로 모음. 도구 쪽 문제와 모델 쪽 한계를 섞지 않도록 규칙을 더함 |
| v2.6 (2026-12-18) | EPI 를 저장소 밖에서 실행하도록 규칙을 더함. EPI 는 분자마다 중간 파일 18개를 작업 폴더에 덮어써서 저장소 안에서 돌리면 어지럽힌다. 이름이 `summary`, `supvp` 처럼 확장자 없는 일반 단어라 `.gitignore` 로 막으면 같은 이름의 다른 파일까지 무시되므로, 작업 폴더를 옮기는 쪽으로 정함 |
| v2.5 (2026-12-18) | 가산점 EPI Suite 분석을 더함(`run_episuite.py`). 배치가 창 조작으로만 되므로 메뉴 번호와 절차를 적었고, EPI 가 SMILES 의 고리 번호를 다시 매겨 문자열 대조가 깨지는 것을 RDKit 정규화로 해결. 조건 온도가 반응물 끓는점보다 높은 경우(프로프라놀롤 2단계)를 보고서에 쓰도록 규칙을 더함 |
| v2.4 (2026-12-18) | 가산점 MOPAC 분석을 `run_mopac.py`로 더함(PM6·COSMO, O-H pKa 상관식, 조건 염기의 짝산 pKa와 비교). 상관식이라 RMSE와 함께 쓰도록 했고, 경계값 2와 친핵성 촉매(피리딘) 전제를 해석 주의로 적음 |
| v2.3 (2026-12-18) | 조건·수율 모델을 다시 돌렸을 때 같은 값이 나오는지 확인한 적이 없어서 `check_rerun.py`를 더함(네 모델 3회 실행, 보존 원본과도 대조). DRFP가 병렬 합산 때문에 소수 15번째 자리에서 달라지는데 이것을 한계로 쓰면 없는 한계를 쓰게 되므로, 판정을 동일·표기 자릿수에서 동일·다름 셋으로 나눔 |

# 작성 주체

- 이 skill은 OpenCode에서 **Solar Pro 4**가 읽고 따른다.
- 모델 결과의 수치는 스크립트가 만든다. Solar Pro 4는 스크립트를 실행하고, `report/report.md`의 글을 직접 작성한다.
- 스크립트, `raw/`의 원본, `summary.json`, `tables/`는 고치지 않는다.
- 완성한 보고서의 7절에 작성 모델(Solar Pro 4)과 하네스(OpenCode)를 쓴다. 다른 모델이나 하네스로 작성했으면 실제로 쓴 것을 쓴다.

# 모델 설정

보고서를 생성하기 전에 아래 값이 맞는지 확인한다. 2026-12-16에 실제 요청 본문과 Upstage 문서로 확인한 값이다.

| 항목 | 값 | 확인한 내용 |
|---|---|---|
| 모델 | `solar-pro4` (Solar Pro 4) | 게이트웨이가 제공하는 Solar 모델은 `solar-pro4`와 `solar-pro3`뿐이다 |
| context | 524288 (512K) | Upstage 문서의 Solar Pro 4 값과 같다 |
| 출력 한도 | 131072 (128K) | 문서 값. 단 아래 `max_tokens`와 다르다 |
| `reasoning_effort` | `max` | OpenCode 설정의 `options.reasoningEffort` |
| 요청 `max_tokens` | 32000 | OpenCode가 고정해 보낸다 |

- **추론을 반드시 켠다.** `reasoning_effort`를 생략하거나 `none`, `minimal`로 두면 추론이 꺼진다. 설정은 OpenCode 전역 설정 파일의 `provider.aimy.models.solar-pro4.options.reasoningEffort`에 둔다. 이 값이 요청의 `reasoning_effort`로 전달되는 것을 확인했다.
- 추론 토큰은 `max_tokens` 32000을 답변과 나눠 쓴다. `max_tokens`를 작게 바꾸면 추론만 하고 답변이 비어 나올 수 있으므로 줄이지 않는다. `limit.output`과 `options.maxTokens`로는 이 값을 바꿀 수 없다.
- `low`, `medium`, `high`, `xhigh`, `max`는 같은 입력에서 문체 규칙 위반 차이가 나타나지 않았다(수준마다 3회). 품질 근거로는 수준을 고를 수 없어, **교수님이 보고서를 돌리는 설정과 맞추려고 `max`로 고정한다.** 결과가 다를 때 추론 수준을 원인에서 뺄 수 있다. 바꾸려면 설정의 값 하나만 고치고 이 표와 보고서 7절을 함께 고친다.
- `max`에서 추론 토큰을 최대 4,966개까지 쓴 것을 확인했다. 32000의 약 15%라 여유가 있다. 그래도 `max_tokens`를 줄이면 추론만 하고 답변이 비어 나온다(2000으로 줄여 재현함).
- 7절에 작성 모델, 하네스와 함께 이 표의 `reasoning_effort`와 `max_tokens`를 쓴다.
- Solar Mini 4.5(`solar-mini-4-5`, `solar-mini4`)는 이 게이트웨이의 API로 부를 수 없다. 모델이 없는 것이 아니라(없으면 404가 온다) 403과 함께 "무료 모델은 앱 안에서만 쓸 수 있고 정책상 API로 부를 수 없다"는 사유가 온다. 키를 다시 넣거나 설정을 고쳐서 풀 수 있는 문제가 아니다. 앱에서는 쓸 수 있으나 OpenCode는 API로 부르므로 이 skill에서는 쓰지 않는다. 보고서에 모델 비교로 넣으려면 Upstage 콘솔 키로 직접 호출해야 한다.

# 입력

| 항목 | 필수 | 예 |
|---|---|---|
| 물질 이름 | 필수 | 프로프라놀롤 (propranolol) |
| SMILES | 필수 | `CC(C)NCC(O)COc1cccc2ccccc12` |
| 선택 이유 | 필수 | `input.json`의 `selection_reason`. 보고서 1절의 근거다 |

SMILES를 RDKit로 읽지 못하거나 이름과 구조가 맞지 않으면 작업을 멈추고 사용자에게 알린다. SMILES를 임의로 만들거나 고치지 않는다.

API 키는 환경변수로만 읽는다. 키를 파일, 로그, 보고서, 화면 출력에 쓰지 않는다.

# 읽을 수 있는 파일

보고서를 쓸 때는 `skill/`, `results/<이름>/`, `report/figures/`만 읽는다. 다른 보고서, 예시 보고서, 시험용 폴더, 다른 물질의 결과는 찾거나 읽지 않는다. 필요한 내용이 위 위치에 없으면 "미확인"으로 쓴다.

# 작업 폴더

모든 명령은 `skill/`, `results/`, `report/`가 있는 프로젝트 폴더에서 실행한다.

```
results/<영문 소문자 이름>/
  input.json            {"name": "...", "name_ko": "...", "smiles": "..."}
  raw/                  모델 원본 출력. 만든 뒤에는 고치거나 지우지 않는다
  names.json            화합물·반응 유형 이름. 검증된 이름만 넣는다
  step_notes.md         단계별 반응 설명. 코드로 검증한 내용만 쓴다
  failures.md           실패 기록
  summary.json, tables/ collect_results.py 가 만든다
  extra/                추가 분석 결과
report/
  report.md, report.docx, figures/
```

# 절차

순서대로 진행한다. 어느 단계든 실패하면 "실패했을 때"를 따른다.

1. **입력 점검** 입력 규칙을 확인하고 `input.json`을 만든다.
2. **경로 예측** 아래 "AiZynthFinder" 절의 `run_aizynth.py`를 실행한다. 경로 파일과 `raw/route_reactions.json`(정방향 단계)이 `raw/`에 생긴다. 형식은 아래와 같다.

   ```json
   [{"forward_step": 1, "unique_reaction_id": "U1",
     "forward_reaction_smiles": "반응물.반응물>>생성물",
     "supported_reaction_class": "names.json 의 reaction_classes 키",
     "retrosynthetic_depth": 2}]
   ```

   `retrosynthetic_depth`는 목표 물질을 만드는 단계가 1이고, 앞 단계로 갈수록 1씩 커진다.
3. **단계 설명** 단계마다 결합 변화와 반응 유형을 `step_notes.md`에 쓴다. 구조 파싱, 원자 보존, 템플릿 재현을 코드로 확인한 내용만 쓰고, 나머지는 "미확인"으로 둔다.
4. **조건·수율 모델 실행** ASKCOS 서버를 띄운 뒤(아래 "ASKCOS" 절) 실행한다.

   ```
   python skill/synthesis-report/scripts/run_models.py --dir results/<이름> --models-root <모델 폴더>
   ```

   `<모델 폴더>`는 `Parrot/`, `rxn_yields/`, `drfp/`가 있는 폴더다. 가상환경 위치가 다르면 `PARROT_PYTHON`, `YIELDBERT_PYTHON`, `DRFP_PYTHON` 환경변수로 지정한다. 스크립트는 이미 있는 원본을 덮어쓰지 않는다. 모델 일부만 실행하려면 `--only parrot drfp`처럼 지정한다. 로그는 `raw/logs/`에 남는다.
5. **버전 기록** 모델 6개의 저장소, 버전 또는 커밋, 체크포인트, 실행 여부를 `raw/model_versions.json`에 쓴다. 실행 스크립트는 이 파일을 만들지 않는다. 확인하지 못한 값은 비운다. 보고서를 쓴 모델의 설정("모델 설정" 절의 값)도 `report_writer` 항목으로 같이 쓴다. 7절에 그 수치를 쓰려면 여기에 근거가 있어야 `check_numbers.py`를 통과한다.

   ```json
   {"parrot": {"role": "합성 조건", "repository": "...", "commit": "...", "executed": true}}
   ```
6. **취합** `python skill/synthesis-report/scripts/collect_results.py --dir results/<이름>`. `names_missing`에 나온 화합물은 확인한 이름만 `names.json`에 추가하고 다시 실행한다. 이름을 지어내지 않는다.
7. **그림** `python skill/synthesis-report/scripts/make_figures.py --dir results/<이름> --out report/figures` (RDKit, Pillow, matplotlib 필요)
8. **보고서 작성** "보고서 구성"과 "문체와 근거"를 따라 `report/report.md`를 쓴다.
9. **점검** `python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/<이름>`. 근거 없는 수치가 있으면 `summary.json`과 `tables/`에서 값을 다시 가져온다. 결과 파일을 고쳐 맞추지 않는다. "보이지 않는 문자"가 0개가 아니면 알려 준 줄의 문자를 표에 적힌 보통 문자로 바꾼다. "문체 규칙 위반"이 0개가 아니면 알려 준 줄을 "문체와 근거"에 맞게 고쳐 쓴다. 검사를 피하려고 문장을 지우지 말고, 같은 사실을 규칙에 맞는 말로 다시 쓴다. **세 가지가 모두 0이 될 때까지 고치고 다시 실행한다.**
10. **변환** `python skill/synthesis-report/scripts/md_to_docx.py report/report.md report/report.docx` (python-docx 필요)

# 사용하는 모델

| 역할 | 모델 | 저장소 |
|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 산출율(수율) | Yield-BERT (rxn_yields) | https://github.com/rxn4chemistry/rxn_yields |
| 산출율(수율) | DRFP | https://github.com/reymond-group/drfp |

보고서 7절 표에는 여섯 모델을 모두 쓴다. 실행하지 않은 모델은 "실행하지 않음"과 이유를 적는다.

# 모델별 입력·실행·출력·해석 주의

## AiZynthFinder

- **입력** 목표 SMILES와 설정 파일(`config.yml`: 확장 정책 `uspto`, 재고 `zinc`)
- **설치** `conda create -n aizynth --override-channels -c conda-forge python=3.10 pip` 후 `pip install aizynthfinder==4.4.1`. 공개 모델과 재고는 `download_public_data <폴더>`로 받는다(`config.yml`이 함께 만들어진다. ZINC 재고는 약 660MB).
- **실행** AiZynthFinder 환경의 Python으로 실행한다.

  ```
  python skill/synthesis-report/scripts/run_aizynth.py --dir results/<이름> --config <config.yml> [--catalog <보충 재고.json>]
  ```

  기본 설정 탐색과 채택용 탐색을 차례로 한다. 채택 경로는 재고에서 완성되고 2단계 이상이며 가지가 갈라지지 않는 경로 중 순위가 가장 앞선 것이다. `--catalog`는 출처와 조회일이 있는 재고 기록만 쓴다. 재고를 지어내지 않는다. 설치되어 있지 않으면 `config_error`로 기록하고 멈춘다. 경로를 지어내지 않는다.
- **출력** `raw/aizynth_summary.json`(탐색 통계와 설정), `raw/aizynth_route.json`(채택 경로 트리), `raw/aizynth_routes_all.json`(전체 후보), `raw/aizynth_plain_summary.json`(기본 설정 결과), `raw/aizynth_catalog_stock.json`(보충한 재고. 없으면 `{"entries": []}`), `raw/route_reactions.json`
- **반응 유형** 스크립트는 정방향 반응 규칙(`run_aizynth.py`의 `CLASSES`)으로 생성물이 재현되는 유형에만 이름을 붙이고, 나머지는 `unclassified`로 둔다. 새 물질의 반응이 `unclassified`로 나오면, 그 반응의 정방향 규칙을 `CLASSES`에 더하고 기존 물질의 분류가 그대로인지 확인한 뒤 다시 실행한다. 규칙 없이 이름을 붙이지 않는다. 이 경우 `names.json`의 `reaction_classes`에 `"unclassified": "반응 유형 미확인"`을 넣는다.
- **채택 확인** 채택 경로의 반응이 화학적으로 타당한지 확인한다. 순위 규칙만으로 고른 경로이므로, 문제가 있으면 보고서에 한계로 쓴다.
- **해석 주의** 경로 점수와 정책 확률은 수율이 아니다. 템플릿 분류 라벨은 실제 반응과 다를 수 있다. 재고 기록은 구매 가능을 뜻하지 않는다. 최상위 경로가 1단계이거나 재고에서 완성되는 다단계 경로가 없으면 한계로 쓰고, 탐색 설정을 바꿨다면 바꾼 내용을 쓴다.

## SynthEx

- **입력** ReactionJSON, RouteJSON. 새 목표 물질에는 LLM 호출이 필요해 키와 비용이 든다.
- **실행** `run_models.py`에 포함되지 않는다. 오프라인 데모는 키 없이 실행되지만 LLM 응답이 시뮬레이션이다.
- **배포본 수정** 배포본은 모델 어댑터가 Google Gen AI SDK 하나뿐이라 `GEMINI_API_KEY`를 요구한다. 수업 게이트웨이를 쓰려고 `provider: openai_compatible`과 어댑터를 더했다. 패치는 `results/aspirin/extra/synthex_gateway_adapter.patch`에 있고, 설정은 같은 폴더의 `synthex.solar.yml`(Solar Pro 4)과 `synthex.aimy.yml`이다. 보고서에는 **모델을 고쳐서 실행했다**고 쓴다.
- **추론 수준** `route_thinking_level`은 `medium`으로 둔다. 같은 입력에 `medium`과 `high`를 각각 한 번 돌려 비교했다. `high`는 경로 단계가 16.1분에서 36.6분으로 늘고 토큰이 356,266개에서 2,131,391개로 늘었으나, 단계가 비는 경로와 출발 물질 이름 오류는 그대로였다. 전략 단계(`strategy_thinking_level`)는 `high`에서 중간체를 지목하므로 켤 수 있다.
- **실행 방법**

  ```
  uv run --env-file .env --python 3.11 --frozen synthex stage strategies '<목표 SMILES>' \
      --config configs/synthex.solar.yml --output runs/<이름> --target-id <이름>
  uv run --env-file .env --python 3.11 --frozen synthex stage routes runs/<이름> \
      --config configs/synthex.solar.yml
  ```
- **출력** 원본 응답과 로그를 `raw/`에 그대로 보존한다.
- **해석 주의** 데모 결과를 실제 예측으로 쓰지 않는다. 자동 실행이 끝까지 완료되지 않을 수 있다. 실행했다면 완료한 단계와 실패 지점을 쓰고, 실행하지 않았다면 사용하지 않았다고 쓴다.

## ASKCOS context_recommender (FP 모델)

- **입력** `{"smiles": "<반응 SMILES>", "reagents": [], "n_conditions": 3}`
- **서버 준비(Docker 없이)** 저장소의 Dockerfile과 같은 버전으로 conda 환경을 만든다.

  ```
  conda create -n askcos-cr --override-channels -c conda-forge python=3.8.17 rdkit=2020.09.5 pip
  conda activate askcos-cr
  pip install fastapi==0.95.1 pillow==10.1.0 protobuf==3.19.0 pydantic==1.10.12 rdchiral==1.1.0 requests==2.31.0 scikit-learn==1.0.2 scipy==1.7.3 tensorflow-cpu==2.7.4 urllib3==1.26.16 uvicorn==0.21.1 zipp==3.20.2
  ```

  모델 파일 `v2.tar.gz`(약 2.2GB, 주소는 저장소의 `scripts/download_trained_models.sh`)를 `app/resources/models/context/`에 풀어 `v2/` 폴더를 만든다.
- **실행** 저장소 폴더에서 서버를 띄운 채로 둔다.

  ```
  python -m uvicorn app.main:app --host 127.0.0.1 --port 9901
  ```

  `run_models.py`가 `POST /api/v2/condition/FP`를 호출한다. 주소가 다르면 `ASKCOS_URL`로 지정한다.
- **출력** `raw/askcos_raw.json`. 후보마다 `agents`, `temperature`(K), `score`
- **해석 주의** 온도는 켈빈이다(°C = K − 273.15). `amt`는 단위가 정의되지 않아 쓰지 않는다. 반응물만 `role`이 `REACTANT`이고 추가 성분에는 역할이 없다. `score`는 시약 점수의 곱이며 수율이 아니다.
- **QUARC** `--quarc`는 반응 SMILES를 외부 서버(askcos.mit.edu)로 보낸다. 사용자가 요청할 때만 쓴다. FP와 다른 모델이므로 `askcos_quarc_raw.json`의 값을 FP 결과로 쓰지 않는다.

## Parrot

- **입력** `route_reactions.json`의 단계 반응 SMILES
- **실행** `run_models.py`가 `worker_parrot.py`를 호출한다(CPU, 설정 `configs/config_inference_use_uspto.yaml`).
- **출력** `raw/parrot_raw.csv`(`rxn_smiles, top-k, catalyst1, solvent1, solvent2, reagent1, reagent2, scores`)
- **해석 주의** 온도를 예측하지 않는다. 빈 칸은 빈 슬롯이다. 성분은 칸 이름 그대로 역할로 쓴다. `scores`는 빔 서치 순위 점수이며 수율이나 확률이 아니다. ASKCOS와 표기가 다를 수 있다(수산화나트륨: `O[Na]`, `[Na+].[OH-]`). 같은 화합물인지 이름으로 맞춰 비교한다. 실행 환경에 따라 점수의 뒷자리가 달라질 수 있다.

## Yield-BERT (rxn_yields)

- **입력** 단계 반응 SMILES. 학습 입력은 반응물, 촉매, 리간드, 염기, 첨가제를 모두 넣은 반응 SMILES다.
- **실행** `run_models.py`가 `worker_yieldbert.py`를 호출한다(체크포인트 `trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10`).
- **출력** `raw/yieldbert_route_results.json`. 단계별 `raw_model_output_percent`와 적용 판정, 학습 범위 안 대조 3건
- **해석 주의** Buchwald–Hartwig 커플링만 학습했다. 범위 밖 반응에도 숫자는 나온다. **같은 성분이라도 SMILES에 적는 순서에 따라 값이 달라진다.** 이 점을 6절의 한계로 쓴다. 대조 입력은 성분을 정렬해 넣는다.

## DRFP + 랜덤 포레스트

- **입력** 단계 반응 SMILES
- **실행** `run_models.py`가 `worker_drfp.py`를 호출한다. 2048비트 지문(반경 3, rings, 수소 포함), AstraZeneca ELN 자료의 split 0, 학습·검증 577건, 나무 1000그루, 시험 225건
- **출력** `raw/drfp_route_results.json`(예측값, 나무 간 표준편차, 적용 판정), `raw/drfp_heldout_metrics.json`(MAE, R², 평균 예측 기준 MAE)
- **해석 주의** DRFP는 지문이며 수율은 회귀 모델이 낸다. 입력 구성이 학습 입력과 다르면 숫자를 수율로 쓰지 않는다.

# 조건 후보 검토

1. 후보마다 성분끼리 반응하는지 확인한다. 충돌 후보는 채택하지 않는다. 판정은 `conditions_top3.csv`의 `adoption` 칸에 채택 · 대안 · 미채택(성분 충돌)으로 적힌다.
2. 자동 검사(`review_flags`)는 **ASKCOS와 Parrot 후보 모두**에 적용되며 세 가지를 잡는다. ① 수소화물과 물·알코올 ② 강산과 염기 ③ 유기금속 시약과 물·알코올. 규칙은 `collect_results.py`의 `conflicts()`에 있다.
3. 자동 검사가 잡지 못하는 조합은 사람이 직접 확인하고, 후보 전부의 판정과 근거를 `extra/condition_review.md`에 쓴다. 조건 성분끼리의 반응만 충돌로 보고, 반응물과의 상호작용은 "주의"로 구분해 적는다.
4. 결론의 채택 조건은 단계마다 **충돌이 없는 ASKCOS 최상위 순위 후보**로 하고 그 온도를 함께 쓴다. Parrot의 충돌 없는 최상위 후보를 나란히 쓴다. 두 모델의 점수는 서로 비교하지 않는다.
5. 채택 조건은 예측 후보이며 실험으로 확인한 조건이 아니다.

# 수율 적용 판정

단계마다 두 모델에 대해 확인하고 `applicable_as_yield_prediction`과 이유를 기록한다.

1. 반응 유형이 학습 범위(아릴 할라이드와 아민의 C–N 커플링) 안에 있는가
2. 입력 구성(조건 성분 포함 여부)이 학습 입력과 같은가

둘 다 "예"일 때만 수율로 보고한다. 아니면 원시 수치는 표에 진단값으로만 두고 보고 수율은 "예측하지 못함"으로 쓴다. 실행 스크립트는 2번을 자동으로 확인하지 않아 항상 "적용 불가"로 기록한다.

취합 결과(`summary.json`의 단계별 수율 항목과 `tables/yields.csv`)에는 두 확인이 따로 남는다. `check_1_reaction_in_scope`는 1번, `check_2_condition_components_present`는 2번이고, 이유는 `applicability_reason`에 단계마다 있다. 단계마다 이유가 다를 수 있으므로(예: 한 단계는 1번에서, 다른 단계는 2번에서 불통과) 보고서에는 단계별로 쓴다. 한 문장으로 합치지 않는다. 학습 범위 안 대조 3건은 물질과 관계없이 같은 값이며 모델 한계 절의 근거다. 원본의 판정 값을 고치지 않는다. 단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 만들지 않는다.

# 보고서 구성

필수 내용은 선택한 물질과 이유, 경로·조건·수율 결과, 모델의 성능과 한계(실패 포함)다. 20쪽 이하로 쓰고, 표와 그림을 먼저 두고 문장은 해석만 쓴다.

| 절 | 내용 | 표·그림 |
|---|---|---|
| 요약 | 경로, 조건, 수율 결과 한 줄씩 | |
| 1. 선택한 물질과 이유 | `input.json`의 `selection_reason`을 근거로, 그 물질이 이 프로젝트에서 맡은 역할까지 쓴다 | |
| 2. 합성 경로 | 단계별 반응과 반응 유형, 채택 기준, 재고 기록 | 그림 1, 표 1 |
| 3. 합성 조건 | 단계마다 두 모델의 상위 3개 후보와 검토 | 표 2~3, 그림 2 |
| 4. 산출율(수율) | 두 모델의 원시 출력, 적용 판정, 보고 수율 | 표 4 |
| 5. 합성 실험에 대한 결론 | 단계별 채택 조건과 수율 | 표 5 |
| 6. 모델의 성능과 한계 | 쓰지 못한 출력과 이유, 평가 성능, 수업 예시와 다른 점 | 표 6, 그림 3, 그림 4 |
| 7. 사용한 모델과 설정 | 여섯 모델의 저장소, 버전, 설정, 실행 여부. 보고서를 쓴 모델과 하네스, 그 추론 수준과 출력 한도 | 표 7 |
| 8. 추가 분석 | 실제로 한 분석만 | 분석마다 표·그림 |
| 부록 | 재현 방법, 용어집 | |

추가 분석(하네스 비교, MOPAC, EPI Suite, Discovery Studio Visualizer)의 수치는 `results/<이름>/extra/`에 저장해 `check_numbers.py`가 확인하게 한다. 하지 않은 분석은 쓰지 않는다. 사람이 제공해야 하는 값이 없으면 "미기록"으로 쓴다.

한 추가 분석이 하나도 없으면 8절의 제목 아래에 **정확히 이 한 문장만** 쓴다.

```
추가 분석은 하지 않았다.
```

절을 비워 두지 않는다. 하지 않은 분석의 이름을 늘어놓거나, 다른 절에 무엇을 반영했는지 쓰지 않는다. 모든 절은 제목만 있고 내용이 없는 상태로 두지 않는다.

# 6절(모델의 성능과 한계)에 들어갈 근거

아래는 실행하면서 확인된 사실이며 모두 6절에 쓴다. 각 항목은 **대조할 수 있는 기록이 있는 것만** 적었다. 해석을 덧붙이지 않고, "확인하지 않음"이라고 적힌 칸은 보고서에서도 확인하지 않은 것으로 둔다.

| 사실 | 수치·기록 | 기록 위치 |
|---|---|---|
| SynthEx의 전략 하나가 단계를 내지 않음 | 전략 3개 중 1개가 0단계. 기록은 `status: ok`, `termination: model_finished` | `results/imatinib/extra/synthex_notes.md` |
| 그 빈 경로는 추론 수준을 올려도 같음 | medium·high 두 실행 모두 두 번째 전략이 0단계 | 같은 파일 |
| 출발 물질 이름이 목표 구조와 다름 | 전략 6개 중 "피페라진" 언급 0회. 목표에는 4-메틸피페라진-1-일메틸기가 있고 모델은 "dimethylaminomethyl"로 적음. RDKit 부분구조 검색으로 대조 | 같은 파일 |
| 원자가 규칙을 어긴 구조를 반복해서 냄 | RDKit 원문 오류 5종(Cl 2결합, O 3결합, N 4결합, 케쿨레화 실패, `*OH`) | 같은 파일 |
| 추론 수준을 올린 값이 비용에 못 미침 | 경로 단계 16.1분→36.6분, 토큰 35.6만→213만, 경로 단계 수는 오히려 줄어듦(5·0·4 → 4·0·3) | 같은 파일 |
| 출력 토큰의 대부분이 추론 토큰 | 290,348 중 284,903 | 같은 파일 |
| 경로 탐색이 끝나고도 경로가 없는 물질이 있음 | 파클리탁셀: 경로 385개 탐색, 재고에서 완성된 경로 0개(`route_failure`) | `results/paclitaxel/failures.md` |
| 수업에서 보고된 실패가 재현되지 않은 경우가 있음 | 아스피린. **실패 사례가 아니다.** 재현되지 않았다는 사실만 쓴다 | `results/aspirin/failures.md` |
| 템플릿 분류가 모든 물질에서 Unrecognized | 4물질 공통 | 각 물질의 `summary.json` |
| 수율 모델을 적용할 수 없는 이유가 단계마다 다름 | 예: 이마티닙 1단계는 반응 유형, 2단계는 조건 성분 없음. 한 문장으로 합치지 않는다 | `summary.json`의 `reasons_by_step` |
| 같은 성분이라도 SMILES에 적는 순서에 따라 Parrot 값이 달라짐 | | `results/<이름>/extra/` |
| 조건 모델이 고른 온도가 반응물의 끓는점보다 높은 경우가 있음 | 프로프라놀롤 2단계: 채택 온도 56.46도, 아이소프로필아민 끓는점 추정 47.3도. 그 온도에서 기체다. 조건 후보에 밀폐·환류에 관한 정보는 없다 | `results/propranolol/extra/episuite_mpbp.json` |
| 조건 온도에서 고체인 반응물이 있음 | 프로프라놀롤 1단계: 채택 온도 18.13도, 1-나프톨 녹는점 추정 67.7도. 조건에 용매(DMF)가 있다 | 같은 파일 |
| 같은 입력을 다시 넣으면 조건·수율 모델 네 가지가 모두 같은 값을 냄 | 이마티닙으로 3회씩 실행. ASKCOS·Parrot·Yield-BERT는 바이트까지 같고, DRFP는 소수 15번째 자리에서만 달라 보고서 표기 자릿수에서 같다(최대 차이 7.1e-15). 보존된 원본과도 같다 | `results/imatinib/extra/rerun_check.json` |
| 도구 쪽 문제로 멈춘 지점이 있음 | `reviewed_routes`가 게이트웨이 400으로 4.7시간 뒤 중단, `routes.tree.json` 저장이 cp949 인코딩으로 중단. **모델이나 화학의 문제가 아니다.** 둘 다 고쳤고 전자는 재실행하지 않음 | `results/imatinib/extra/synthex_notes.md` |

경로 예측 두 도구의 차이는 표로 넣는다. 단계 수(AiZynthFinder 2 · SynthEx 4~5), 재고 완성 여부, 조건 포함 여부, 근거 방식(USPTO 템플릿 · 전략 우선 분해), 실패 양상을 비교한다. **어느 쪽이 옳은지는 확인하지 않았으므로 우열을 쓰지 않는다.**

도구 쪽 문제(인코딩, 어댑터, 서버 접속)와 모델 쪽 한계(구조 인식, 빈 경로, 적용 범위)를 같은 문단에 섞지 않는다. 앞의 것은 고치면 사라지고 뒤의 것은 남는다.

# 반드시 넣을 내용

`results/<이름>/extra/report_notes.md`가 있으면 보고서를 쓰기 전에 읽는다.

정책 확률이 예시와 다른 항목에는 `report/figures/fig4_policy.png`를 **그림 4**로 함께 넣고, 그 아래에 단계별 차이를 한두 문장으로 해석한다. 두 설정에서 어느 단계의 확률이 오르고 내렸는지만 쓰고, 원인은 확인하지 않았으므로 추정하지 않는다. 표의 수치를 문장으로 다시 나열하지 않는다.

- 그 파일의 항목을 **하나도 빠뜨리지 않고** 지정한 절에 쓴다. 파일의 문장을 그대로 붙이지 않고 "문체와 근거"를 따라 쓴다. 파일 이름과 경로는 본문에 쓰지 않는다.
- 파일에 적힌 사실보다 넓게 말하지 않는다. 확인하지 않았다고 적힌 원인은 추정하지 않는다.
- 완료 점검에서 항목마다 어느 절에 썼는지 답한다.

# 문체와 근거

- 한국어 평서문(~다)으로 쓴다. 한 문단은 세 문장 이하다.
- 수치, SMILES, 화합물 이름은 `summary.json`, `tables/`, `names.json`, `extra/`에서만 가져온다. 값이 없으면 "예측하지 못했다"고 쓴다.
- 화학 설명(결합 변화, 반응 유형)은 `step_notes.md`에 있는 내용만 쓴다. 명칭, 원자 번호, 아민 차수를 새로 설명하지 않는다.
- "참고용입니다" 같은 면책 문구를 쓰지 않는다. 한계는 어떤 값이 어떤 조건에서 맞지 않았는지로 한 번만 쓴다.
- 작업 과정("요청에 따라", "스크립트를 실행하여"), 파일 경로, 파일 이름을 본문에 쓰지 않는다. 부록의 재현 방법은 예외다. `report_notes.md`, `summary.json`처럼 결과 폴더 안의 파일 이름도 쓰지 않는다. 그 내용을 어느 절에 반영했는지는 보고서가 아니라 완료 점검에서 답한다.
- **값의 출처를 본문에서 밝히지 않는다.** 어느 파일, 어느 키, 어느 칸에서 가져왔는지 쓰지 않는다. 값만 쓴다. "반응 유형은 `summary.json`의 `reaction_class_ko`를 썼다"가 아니라 "반응 유형은 에터 생성이다"로 쓴다. 출처는 부록의 재현 방법에만 쓴다.
- **지시문 말투를 보고서에 옮기지 않는다.** 읽는 자료(특히 `extra/`의 메모)는 작성자에게 주는 지시문으로 쓰여 있다. "~라고 쓴다", "~라고 쓰지 않는다", "~는 기재한다", "~만 확인한다", "추정하지 않는다" 같은 문장은 지시이지 보고 내용이 아니다. 지시는 따르되 옮겨 적지 않고, 사실만 평서문으로 쓴다.
  - 나쁜 예: `따라서 "재고를 보충해야만 2단계 경로가 나온다"고 쓰지 않는다.`
  - 좋은 예: `기본 설정에서도 재고에서 완성되는 다단계 경로가 9건 있었다.`
- **그림과 표를 가리키는 문장을 쓰지 않는다.** "그림 4는 이 차이를 보여준다", "표 7에 정리한다" 같은 문장은 빼고, 해석을 바로 쓴다. 그림과 표에는 이미 번호와 제목이 있다.
- 그림에 있는 수치도 문장으로 다시 나열하지 않는다. 그림이 수치를 보여주면 문장은 방향과 뜻만 쓴다.
- 이 규칙을 지켰다는 말 자체를 보고서에 쓰지 않는다. "처음 나올 때 한 번 썼다", "이유와 함께 적는다", "표와 같이 썼다" 같은 문장은 독자에게 주는 정보가 아니라 지시문을 옮긴 것이다. 규칙은 지키되 언급하지 않는다.
- 표에 있는 수치를 문장으로 다시 나열하지 않는다. 같은 설명을 반복하지 않는다.
- 산출율은 처음에 "산출율(수율)"로 쓰고 이후 "수율"로 쓴다. 예측값에는 "예측" 또는 "추정"을 붙인다.
- 모델 점수(정책 확률, ASKCOS 점수, Parrot 점수)가 수율이 아님을 처음 나올 때 한 번 쓴다.
- 하이픈은 보통 하이픈(`-`), 공백은 보통 공백만 쓴다. 줄바꿈 없는 하이픈(U+2011), 비분리 공백(U+00A0), 폭 없는 공백 같은 문자는 쓰지 않는다. 화면으로는 똑같아 보이지만 이름 대조와 검색이 조용히 깨진다. 모델 이름은 `Yield-BERT`처럼 보통 하이픈으로 쓴다.

# 실패했을 때

중단한 단계, 원문 오류, 구분을 `results/<이름>/failures.md`에 쓰고 보고서 6절에 같은 내용을 쓴다. 대체 값을 만들지 않는다. `run_models.py`의 실패는 스크립트가 기록한다.

| 구분 | 뜻 | 예 |
|---|---|---|
| `config_error` | 설치, 파일, 서버 접속 문제 | ASKCOS 서버 연결 거부, 모델 파일 없음 |
| `model_error` | 실행됐으나 모델이 유효한 출력을 내지 못함 | 응답 형식 이상 |
| `route_failure` | 경로 탐색이 끝났으나 조건에 맞는 경로가 없음 | 재고에서 완성되는 경로 없음 |

- 같은 실패를 반복해서 재시도하지 않는다. 설정 오류를 고친 뒤에는 한 번 다시 실행할 수 있다.
- 모델이 숫자를 냈어도 적용 판정이 "아니오"이면 6절 표에 넣는다.
- `collect_results.py`는 경로 파일 4개와 ASKCOS, Parrot, Yield-BERT, DRFP 원본이 모두 있어야 실행된다. 하나라도 없으면 취합을 멈추고, 어느 파일이 왜 없는지 사용자에게 알린다. 빈 파일이나 다른 물질의 결과로 채우지 않는다.

## 경로가 없는 물질

`route_failure`로 끝난 물질은 `raw/route_reactions.json`이 생기지 않는다. 조건 모델과 수율 모델은 이 파일을 입력으로 쓰므로 실행할 것이 없다. 이때는 아래를 따른다.

1. `run_models.py`, `collect_results.py`, `make_figures.py`를 실행하지 않는다. 입력이 없어서 멈추는 것이 정상이며, 억지로 실행해 빈 결과를 만들지 않는다.
2. `failures.md`에 탐색 설정, 탐색한 경로 수, 재고에서 완성된 경로 수, 원문 메시지를 쓴다.
3. 네 모델을 "실행하지 않음"으로 적고, 모델의 실패가 아니라 앞 단계의 결과가 없기 때문이라고 구분해 쓴다.
4. 보고서에서는 2절과 6절에만 쓴다. 경로·조건·수율 표에는 이 물질의 줄을 넣지 않는다.
5. 탐색 제한을 늘리면 결과가 달라질 수 있으므로, 어느 설정에서의 결과인지 함께 쓴다.

# 완료 점검

최종 답변에 다음을 쓴다.

- 필수 내용 세 가지가 각각 몇 절에 있는지
- 실행하지 않은 모델과 이유
- `check_numbers.py` 결과(확인한 수치 수, 근거를 찾지 못한 수치 수, 보이지 않는 문자 수, 문체 규칙 위반 수). 셋 다 0이어야 한다
- 이번 생성에 쓴 `reasoning_effort` 값과, 그 값을 7절에 썼는지
- 20쪽 이하인지(확인하지 못했으면 그렇게 쓴다)

# 재현과 개선

같은 입력으로 다시 작성해도 채택 경로, 조건 후보, 수율 판정, 결론이 같아야 한다. 문체가 어색하거나 결과가 달라지면 `report.md`를 직접 고치지 않고 이 파일의 규칙을 고쳐 다시 생성하며, "버전 기록"에 한 줄을 남긴다.

## EPI Suite 분석 (가산점)

반응물·생성물의 녹는점·끓는점을 구해 조건 모델이 고른 반응 온도에서 각 물질이 고체·액체·기체 중 무엇인지 본다.

EPI Suite(`C:\EPISUITE41\EPIWINNT.exe`)는 **명령줄이 없다.** 배치 실행은 창을 조작해야 하며, 사람이 메뉴를 누를 때 윈도우가 보내는 것과 같은 메시지를 보내 자동으로 할 수 있다. 메뉴 항목의 번호는 다음과 같다.

| 항목 | 번호 |
|---|---|
| SMILES 배치 파일 입력 | 45 |
| CAS 번호 배치 파일 입력 | 47 |

절차는 이렇다. ① 창을 앞으로 보낸 뒤 `WM_COMMAND`(0x0111)로 45를 보낸다. 창이 뒤에 있으면 메뉴 명령을 받지 않는다. ② "Select Batch Text Format"에서 `StringFormat`(버튼 1)을 고른다. 한 줄에 SMILES 하나인 형식이다. ③ 파일 대화상자에서 `Alt+N`으로 파일 이름 칸에 포커스를 주고 경로를 **타이핑**한다. 칸에 글자를 직접 써넣는 방법(`SetWindowText`)으로는 대화상자가 값을 받아들이지 않는다. ④ "Batch Run Message"에서 Continue, "Mark Batch Options"에서 `Full Output`(버튼 1103)을 고르고 `Start Batch`(버튼 1704362 위치의 버튼 1)를 누른다. ⑤ 결과는 `EPIBAT01.OUT`이며 **EPI 를 실행한 작업 폴더**에 떨어진다.

입력 경로에 한글이 있으면 타이핑이 깨지므로 ASCII 경로(예: `C:\Users\Public\epi_batch\`)에 입력 파일을 둔다.

**EPI 는 작업 폴더를 어지럽히므로 저장소 밖에서 실행한다.** `EPIBAT01.OUT` 말고도 분자 하나를 계산할 때마다 중간 파일을 작업 폴더에 덮어쓴다. 2026-12-18 실행에서 나온 것은 18개였다: `HENRYVAL`, `aopval`, `biowval`, `koaval`, `kocwval`, `kocwval2`, `logpestx`, `logpval`, `mpvpval`, `phival`, `stpvalsx`, `sumbrief.epi`, `summary`, `supvp`, `vpbpmp`, `wsolval`, `xfugac3`, `xsmiles`. 내용은 마지막 분자 것만 남으므로 쓸모가 없고, 버릴 것이다.

이 파일들을 `.gitignore` 에 넣지 않는다. `summary`, `supvp` 처럼 확장자 없는 일반 단어라 나중에 쓸 같은 이름의 파일까지 무시된다. 대신 **EPI 를 입력 파일이 있는 ASCII 폴더(`C:\Users\Public\epi_batch\`)를 작업 폴더로 삼아 실행하고**, 끝난 뒤 `EPIBAT01.OUT` 만 `results/episuite_batch/` 로 옮긴다. 저장소 안에서 실행해 찌꺼기가 생겼으면 위 18개를 지운다.

읽는 쪽은 스크립트가 한다.

```
python skill/synthesis-report/scripts/run_episuite.py --batch-output results/episuite_batch/EPIBAT01.OUT --dir results/<이름> [results/<이름2> ...]
```

- **EPI 는 SMILES 를 되돌려 쓸 때 고리 번호를 다시 매기고 결합 기호를 뺀다**(`Sc1ccccc1N1CCNCC1` → `Sc2ccccc2N1CCNCC1`). 문자열로 맞추면 분자를 놓치므로 RDKit 으로 읽어 정규 SMILES 로 대조한다.
- **SMILES 배치는 실험 데이터베이스를 조회하지 않는다.** 나오는 값은 전부 MPBPWIN 추정값이다. 실험값이 필요하면 CAS 번호로 다시 돌린다(메뉴 47). 보고서에는 추정값임을 밝힌다.
- 녹는점은 두 방법(Joback, Gold·Ogle)의 평균인 `Selected MP`를 쓴다. 끓는점은 Adapted Stein and Brown 방법 값이다.
- 조건 온도가 **반응물의 끓는점보다 높으면** 그 물질은 그 온도에서 기체다. 밀폐·환류가 필요하다는 뜻이며, 조건 후보가 그것까지 말해 주지는 않는다. 이 어긋남을 6절이나 8절에 쓴다.
- 조건 온도가 **반응물의 녹는점보다 낮으면** 그 물질은 고체다. 용매가 있으면 녹을 수 있으므로 "반응이 안 된다"고 쓰지 않는다. 고체라는 사실과 조건에 용매가 있는지만 쓴다.

## MOPAC pKa 분석 (가산점)

```
python skill/synthesis-report/scripts/run_mopac.py --dir results/<이름>
```

`aizynth` 환경에서 실행한다(RDKit이 필요하다). MOPAC 실행 파일은 `--mopac` 또는 `MOPAC_EXE`로 지정하며 기본값은 `C:\Program Files\MOPAC\bin\mopac.exe`다. 결과는 `extra/mopac_pka.json`과 `extra/mopac_pka.csv`에 쓴다.

하는 일은 셋이다. ① 중성 분자를 PM6(COSMO 물)로 계산해 O-H의 산소와 수소 전하를 점검한다. ② 중성과 음이온의 생성 엔탈피 차이를 실험 pKa를 아는 기준 물질 13개로 만든 직선에 대입해 pKa를 추정한다. ③ 그 단계 조건에 든 염기의 짝산 pKa와 견준다.

- **처음부터 계산한 pKa가 아니다.** 기준 물질에 맞춘 상관식이므로 보고서에는 **RMSE와 함께** 쓴다. 전체 RMSE와 분류별(알코올·페놀·카복실산) RMSE가 다르면 대상이 속한 분류의 값을 쓴다.
- O-H만 다룬다. N-H, S-H, C-H는 기준 물질과 상관식이 달라 넣지 않았다. 분자에 아민이 함께 있으면 실제 조건에서는 그 아민이 양성자를 받은 상태일 수 있는데 계산은 중성으로 한다. 이 점을 한계로 쓴다.
- 짝산과의 차이가 **2 pKa 단위**를 넘으면 "탈양성자 가능"으로 적는다. 이 2는 정해 둔 경계값이며 측정된 값이 아니다. 차이가 2~3이면 경계에 있다고 쓰고 단정하지 않는다.
- **염기가 양성자를 떼는 방식으로 작용한다는 전제**에서만 이 비교가 성립한다. 피리딘처럼 친핵성 촉매로 작용하는 경우에는 pKa 비교로 "불리"가 나와도 반응이 진행될 수 있다. 비교 결과가 "불리"일 때 반응이 안 된다고 쓰지 않는다.
- 문헌 pKa를 아는 대상은 상관식에 넣지 않고 맞는지 확인하는 데만 쓴다. `source`가 "확인 필요"인 문헌값은 출처를 채우기 전에는 보고서에 쓰지 않는다.

## 모델 재실행 검사

보고서가 인용하는 수치가 다시 돌려도 나오는 값인지 확인한다. 규칙을 고친 뒤에도 같은 검사를 한다.

```
python skill/synthesis-report/scripts/check_rerun.py --dir results/<이름> --models-root <모델 폴더> --runs 3
```

보존된 `raw/`는 건드리지 않는다. 임시 폴더에서 3회 실행해 **실행끼리** 같은지와 **보존된 원본과** 같은지를 둘 다 대조하고, 결과를 `results/<이름>/extra/rerun_check.json`에 쓴다.

ASKCOS는 서버(`127.0.0.1:9901`)를 띄운 채로 검사한다. 서버가 꺼져 있으면 ASKCOS만 `error`로 기록되고 나머지 모델은 계속 검사한다. `--only`로 일부만 돌리면 **기록 파일이 그 모델 것만 남으므로**, 전체 기록이 필요하면 `--only` 없이 한 번 돌린다.

판정은 세 가지로 나뉜다. 섞어서 쓰지 않는다.

| 판정 | 뜻 | 보고서 처리 |
|---|---|---|
| 동일 | 바이트까지 같다 | 쓸 것이 없다 |
| 표기 자릿수에서 동일 | 차이가 소수 둘째 자리 아래에서만 난다 | 수치는 그대로 쓴다. 한계로 쓰지 않는다 |
| 다름 | 보고서가 쓰는 자리에서 값이 바뀐다 | 그 수치를 보고서에 쓰지 않고, 왜 바뀌는지 확인한 뒤 쓴다 |

마지막 자리만 흔들리는 것과 값이 실제로 바뀌는 것을 같은 말로 적지 않는다. 앞의 것을 한계로 쓰면 없는 한계를 쓰는 것이고, 뒤의 것을 넘기면 틀린 수치를 쓰는 것이다.
