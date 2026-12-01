# 편의점 단백질 조합 최적화

나이·직업·운동 여부와 관계없이 누구나, 편의점(CU)에서 예산 안에 필요한 단백질을 가장 싸게 채우는 상품 조합을 찾는다. 같은 문제를 Greedy / DP / Branch and Bound 로 풀고 비교한다.

## 문제 (웹 앱과 Python 코드가 같다)

- 단백질 합 ≥ R, 가격 합 ≤ B 를 만족하면서 가격 합을 최소로 한다.
- 같은 상품을 여러 개 살 수 있다 (x = 0, 1, 2, …). 최소 비용 무한 배낭 문제다.
- 1+1·2+1 행사는 묶음과 낱개를 각각 살 수 있다.
- 칼로리와 다른 영양 조건은 없다. 단백질은 g 단위로 내린다.

Python 3 (3.13.13에서 실행), 외부 라이브러리 없음.

## 폴더

| 폴더 | 내용 |
|---|---|
| algorithms/ | common.py(데이터 읽기·검산), greedy.py, dp.py, bnb.py, combos.py(웹의 조합 목록과 같은 방법) |
| tests/ | test_algorithms.py(완전탐색·DP 대조), test_inputs.json(실험 입력 A1~A5, B1~B5와 정답) |
| scripts/ | 데이터 수집·매칭(collect_cu, download_mfds, match_v2, select_items), 실험(run_experiment), 웹(export_web, bundle_web, export_web_check) |
| data/ | raw(CU 수집), processed(매칭 결과), selected(실험·웹용 상품) |
| results/ | experiment.md(비교 실험 결과), experiment.json |
| web/ | index.html + algo.js(웹 앱), 단백질조합기.html(파일 하나로 묶은 것), check.html(Python 과 결과 대조) |
| docs/ | [데이터 처리 과정](docs/데이터_처리_과정.md) |
| archive/ | 칼로리 조건·0/1 제한이 있던 옛 버전 (현재 문제와 다름, 참고용) |

## 실행

```
python -I tests/test_algorithms.py       # 정확성 검증
python -I scripts/run_experiment.py      # 세 알고리즘 비교 -> results/experiment.md
python -I scripts/export_web.py          # 상품 데이터 -> web/items.json
python -I scripts/bundle_web.py          # 웹 앱을 파일 하나로 묶기
python -I scripts/export_web_check.py    # 웹 대조용 기대값 (몇 분 걸림)
```

웹 앱은 `web/단백질조합기.html` 을 내려받아 더블클릭하면 바로 열린다. 웹과 Python 대조는 `web` 폴더에서 `python -m http.server` 를 켜고 `check.html` 을 연다.

## 저장소에 없는 것

식약처 원본 DB(data/mfds, data/cache, 약 700MB)는 GitHub 파일 한도(100MB)를 넘어서 올리지 않았다. 다시 만들려면 `python scripts/download_mfds.py`를 실행한다. 매칭 결과는 data/processed와 data/selected에 있어서, 실험과 웹 앱은 원본 없이 돌아간다.
