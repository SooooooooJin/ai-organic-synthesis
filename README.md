# AI 신약 유기합성 기말 프로젝트

물질 이름과 SMILES를 입력하면 합성 경로·반응 조건·산출율(수율) 예측 모델을 실행하고, 그 결과만 근거로 구조 이미지가 들어간 합성 보고서를 작성하는 skill이다.

보고서 글은 **Solar Pro 4**가 `skill/synthesis-report/SKILL.md`를 읽고 쓴다. 수치는 모두 스크립트가 만든다. 보고서 문체를 고칠 때는 `report.md`를 직접 고치지 않고 `SKILL.md`의 규칙을 고친 뒤 다시 생성한다.

## 폴더 구성

| 위치 | 내용 |
|---|---|
| `skill/synthesis-report/SKILL.md` | 보고서를 쓰는 모델이 따르는 지침. 모델 6종의 저장소 주소, 모델별 입력·실행·출력·해석 주의, 수율 적용 판정, 보고서 구성, 문체 규칙, 실패 처리 |
| `skill/synthesis-report/scripts/` | 모델 실행 코드(`run_aizynth.py`, `run_models.py`, `worker_*.py`)와 후처리·검사 코드(`collect_results.py`, `make_figures.py`, `check_numbers.py`, `check_rerun.py`, `md_to_docx.py`) |
| `results/<물질>/` | 입력(`input.json`), 모델 원본 출력(`raw/`), 이름·단계 설명(`names.json`, `step_notes.md`), 정리 결과(`summary.json`, `tables/`), 실패 기록(`failures.md`), 추가 분석(`extra/`) |
| `report/` | `report.md`, `report.docx`, `figures/` |
| `tools/check_keys.py` | 제출 전 API 키 노출 검사 |

물질 폴더는 다섯 개다.

| 폴더 | 역할 |
|---|---|
| `propranolol` | 기준. 수업 예시와 같은 물질 |
| `imatinib` | 메인 |
| `vortioxetine` | 추가 사례 |
| `paclitaxel` | 실패 사례. 경로 385개를 탐색했으나 재고에서 완성된 경로가 없다 |
| `aspirin` | 수업에서 보고된 실패가 재현되지 않은 사례 |

## 사용하는 모델

| 역할 | 모델 | 저장소 |
|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 산출율(수율) | Yield-BERT (rxn_yields) | https://github.com/rxn4chemistry/rxn_yields |
| 산출율(수율) | DRFP | https://github.com/reymond-group/drfp |

모델별 설치 방법과 출력 해석 주의는 `SKILL.md`의 "모델별 입력·실행·출력·해석 주의" 절에 모델마다 적혀 있다.

## 설치

모델마다 의존성이 충돌해서 환경을 나눈다. 아래는 이 프로젝트에서 쓴 구성이다.

| 환경 | Python | 쓰는 곳 |
|---|---|---|
| conda `aizynth` | 3.10 | AiZynthFinder, 후처리 스크립트(RDKit·Pillow·matplotlib) |
| conda `askcos-cr` | 3.8.17 | ASKCOS context_recommender 서버 |
| venv `.venv-chem-ml` | 3.11 | Parrot, Yield-BERT |
| venv `.venv-drfp-win` | 3.13 | DRFP + 랜덤 포레스트 |

```
# 경로 예측 + 후처리
conda create -n aizynth --override-channels -c conda-forge python=3.10 pip
conda activate aizynth
pip install aizynthfinder==4.4.1 python-docx
download_public_data <데이터 폴더>      # 공개 모델·ZINC 재고, 약 660MB. config.yml이 함께 생긴다

# 조건 모델 서버
conda create -n askcos-cr --override-channels -c conda-forge python=3.8.17 rdkit=2020.09.5 pip
conda activate askcos-cr
pip install fastapi==0.95.1 pillow==10.1.0 protobuf==3.19.0 pydantic==1.10.12 rdchiral==1.1.0 \
            requests==2.31.0 scikit-learn==1.0.2 scipy==1.7.3 tensorflow-cpu==2.7.4 \
            urllib3==1.26.16 uvicorn==0.21.1 zipp==3.20.2
```

ASKCOS 모델 파일 `v2.tar.gz`(약 2.2GB, 주소는 저장소의 `scripts/download_trained_models.sh`)를 `app/resources/models/context/`에 풀어 `v2/` 폴더를 만든다.

Parrot, Yield-BERT, DRFP는 각 저장소의 설치 안내를 따른다. 세 저장소를 한 폴더(아래 `<모델 폴더>`) 아래에 두고, 그 폴더에 `.venv-chem-ml`(Parrot·Yield-BERT)과 `.venv-drfp-win`(DRFP)을 만든다. 가상환경 이름이나 위치가 다르면 `PARROT_PYTHON`, `YIELDBERT_PYTHON`, `DRFP_PYTHON` 환경변수로 Python 실행 파일을 직접 지정한다.

Yield-BERT는 체크포인트 `trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10`을 쓴다.

## 실행

모든 명령은 이 폴더(`skill/`, `results/`, `report/`가 있는 곳)에서 실행한다. `<이름>`은 영문 소문자 물질 이름이다.

**1. 입력 만들기** — `results/<이름>/input.json`

```json
{"name": "imatinib", "name_ko": "이마티닙", "smiles": "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1",
 "selection_reason": "이 물질을 고른 이유. 보고서 1절에 쓰인다"}
```

SMILES를 RDKit으로 읽지 못하면 작업을 멈춘다. SMILES를 임의로 만들거나 고치지 않는다.

**2. 합성 경로** — `aizynth` 환경에서

```
python skill/synthesis-report/scripts/run_aizynth.py --dir results/<이름> --config <데이터 폴더>/config.yml
```

**3. 조건·수율 모델** — ASKCOS 서버를 띄운 채로 둔다.

```
# 터미널 A: askcos-cr 환경, context_recommender 저장소 폴더에서
python -m uvicorn app.main:app --host 127.0.0.1 --port 9901

# 터미널 B: 프로젝트 폴더에서
python skill/synthesis-report/scripts/run_models.py --dir results/<이름> --models-root <모델 폴더>
```

서버 주소가 다르면 `ASKCOS_URL`로 지정한다. 모델 일부만 실행하려면 `--only parrot drfp`처럼 쓴다. 원본 출력은 `raw/`에, 로그는 `raw/logs/`에 남으며 이미 있는 파일을 덮어쓰지 않는다.

**4. 취합·그림·보고서·검사** — `aizynth` 환경에서

```
python skill/synthesis-report/scripts/collect_results.py --dir results/<이름>
python skill/synthesis-report/scripts/make_figures.py   --dir results/<이름> --out report/figures
# 여기서 Solar Pro 4가 SKILL.md를 읽고 report/report.md 를 쓴다
python skill/synthesis-report/scripts/check_numbers.py  --report report/report.md --dir results/<이름>
python skill/synthesis-report/scripts/md_to_docx.py     report/report.md report/report.docx
```

`check_numbers.py`는 근거 없는 수치, 보이지 않는 문자, 문체 규칙 위반 세 가지를 센다. **세 가지가 모두 0이 될 때까지** 보고서를 고치고 다시 실행한다. 결과 파일을 고쳐 보고서에 맞추지 않는다.

## 보고서를 쓰는 모델 설정

OpenCode에서 Solar Pro 4로 생성한다. 추론을 끈 채로 생성하면 품질이 떨어지므로 아래 값을 먼저 확인한다.

| 항목 | 값 |
|---|---|
| 모델 | `solar-pro4` |
| `reasoning_effort` | `max` |
| 요청 `max_tokens` | 32000 (OpenCode가 고정해 보낸다) |

`reasoning_effort`는 OpenCode 전역 설정 `~/.config/opencode/opencode.jsonc`의 `provider.aimy.models.solar-pro4.options.reasoningEffort`에 둔다. 값을 생략하거나 `none`, `minimal`로 두면 추론이 꺼진다. 자세한 근거는 `SKILL.md`의 "모델 설정" 절에 있다.

## API 키

키는 **환경변수로만** 읽는다. 파일, 로그, 보고서, 화면 출력에 쓰지 않는다. 제출 전에 검사한다.

```
python tools/check_keys.py
```

## 저장소에 넣지 않은 것

| 대상 | 이유 |
|---|---|
| 모델 가중치·재고 데이터 (`*.onnx`, `*.hdf5`, ASKCOS `v2/`) | 용량이 크다. 위 주소에서 받는다 |
| 가상환경 (`.venv*/`) | 각자 환경에서 만든다 |
| 실행 로그 (`raw/logs/*.log`) | 개인 폴더 경로가 들어 있다. 실패와 중단 지점은 각 물질의 `failures.md`에 정리했다 |
