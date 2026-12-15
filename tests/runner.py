"""기준 DB 복사본으로 테스트하는 러너.

Django 기본 러너는 빈 테스트 DB를 새로 만든다. 여기서는 그 대신
1) 기준 DB(업그레이드 전 실제 데이터)를 테스트 DB 파일로 복사하고
2) 현재 코드의 migrate 를 돌리고(새 판이면 업그레이드 마이그레이션이 여기서 돈다)
3) 검색 색인을 다시 만든다(update_index: 판을 올린 뒤 운영에서도 하는 단계)
그래서 "올린 뒤에도 데이터가 그대로인가"를 실제 데이터로 확인한다.
"""
import os
import shutil

from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.test.runner import DiscoverRunner


class BaselineDBRunner(DiscoverRunner):
    def setup_databases(self, **kwargs):
        baseline = settings.BAKERY_BASELINE_DB
        target = settings.BAKERY_TEST_DB
        if not os.path.exists(baseline):
            raise RuntimeError(
                f'기준 DB가 없다: {baseline}\n'
                '업그레이드 전 DB를 복사해 만든다: copy bakerydemodb bakerydemodb.baseline')
        connections.close_all()
        if os.path.exists(target):
            os.remove(target)
        shutil.copyfile(baseline, target)
        call_command('migrate', interactive=False, verbosity=0)
        call_command('update_index', verbosity=0)
        return None

    def teardown_databases(self, old_config, **kwargs):
        connections.close_all()
