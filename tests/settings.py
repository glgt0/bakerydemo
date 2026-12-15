"""기능 고정 테스트 전용 설정.

실제 DB(bakerydemodb)를 건드리지 않는다. 러너(tests/runner.py)가 기준 DB
(bakerydemodb.baseline)를 bakerydemodb.test 로 복사하고 migrate 한 뒤 테스트한다.
이 파일은 앱 판(옛 판 / 새 판)과 상관없이 그대로 쓰인다.
"""
import os

from bakerydemo.settings.dev import *  # noqa: F401,F403
from bakerydemo.settings.dev import BASE_DIR, DATABASES

# 운영과 같은 화면(404 템플릿 등)을 보도록 DEBUG를 끈다.
DEBUG = False
ALLOWED_HOSTS = ['*']

BAKERY_BASELINE_DB = os.environ.get(
    'BAKERY_BASELINE_DB', os.path.join(BASE_DIR, 'bakerydemodb.baseline'))
BAKERY_TEST_DB = os.environ.get(
    'BAKERY_TEST_DB', os.path.join(BASE_DIR, 'bakerydemodb.test'))

DATABASES = {
    'default': {**DATABASES['default'], 'NAME': BAKERY_TEST_DB},
}

TEST_RUNNER = 'tests.runner.BaselineDBRunner'

# 비밀번호 해시 판이 올라가도 로그인은 같아야 하므로 해셔 설정은 앱 기본값을 따른다.
