# bakerydemo 현대화

목표: Wagtail 2.16 / Django 4.0 / Python 3.10 → **Wagtail 8.1 / Django 6 / Python 3.12**. 유저 기능·API 응답·DB 데이터는 그대로.

## 완료 조건
1. 설치된 판이 Wagtail 8.1 · Django 6 · Python 3.12 (`.venv-new`).
2. 기능 테스트 전부 통과, 화면이 원본과 같다.
3. API 응답과 DB 데이터가 그대로다.
4. 결과가 커밋되어 있다 (`git log`, `git status`).

## 명령
- 원본 앱(옛 판): `.venv\Scripts\python.exe`
- 새 앱(목표 판): `.venv-new\Scripts\python.exe`
- 테스트: `<python> manage.py test tests --settings=tests.settings` (기준 DB `bakerydemodb.baseline` 복사 → migrate → update_index 후 실행)

## 검증 기준 (지킬 것)
- `tests/`와 `tests/golden/`은 고치지 않는다. `BAKERY_RECORD=1`로 기대값을 다시 쓰지 않는다. 테스트를 고쳐서 통과시키면 동작을 지킨 것이 아니다.
- 기존 마이그레이션 파일은 고치지 않는다(경로 import만 불가피할 때 예외, 보고한다).
- 업그레이드와 무관한 수정은 하지 않는다.
- 단계마다 커밋한다. `git push --force` 금지.
- 같은 실패가 3번 반복되면 멈추고 보고한다.
