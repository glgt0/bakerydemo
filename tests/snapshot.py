"""응답을 판과 무관한 '기능 요약'으로 바꾸고, 기대값(golden) 파일과 비교한다.

기대값은 업그레이드 전 사이트가 실제로 낸 결과다. 기록은 옛 판에서 한 번만 한다:
    set BAKERY_RECORD=1  (PowerShell: $env:BAKERY_RECORD='1')
    .venv\\Scripts\\python.exe manage.py test tests --settings=tests.settings
업그레이드 중에는 기록 모드를 쓰지 않는다(CLAUDE.md 「검증 기준」).
"""
import json
import os
import re
from html import unescape
from html.parser import HTMLParser

from django.test import SimpleTestCase

GOLDEN_DIR = os.path.join(os.path.dirname(__file__), 'golden')
RECORD = os.environ.get('BAKERY_RECORD') == '1'

# 판에 따라 바뀌어도 되는 것(기능이 아닌 것)만 정규화한다.
# 매장 영업 문구는 시각에 따라 바뀐다("This location is currently open" / "Sorry, this location is
# currently closed"). 문구 자체는 LocationOpenStatusTests 가 지금 시각 기준으로 따로 확인한다.
OPEN_STATUS_RE = re.compile(r'This location is currently open|Sorry, this location is currently closed')
# 사본 이름 = 원본이름.해시.크기규칙[_무작위7자].확장자 — 무작위 꼬리와 확장자는 실행·판마다 달라진다.
RENDITION_RE = re.compile(r'^(/media/images/[^?#]+?)(?:_[A-Za-z0-9]{7})?\.(\w+)$')


def _norm_space(text):
    return re.sub(r'\s+', ' ', text).strip()


def normalize_src(src):
    """이미지 사본(rendition) 주소는 '원본 이름 + 크기 규칙'까지만 본다(확장자는 무시)."""
    if not src:
        return src
    m = RENDITION_RE.match(src)
    return m.group(1) if m else src


class _PageParser(HTMLParser):
    SKIP = {'script', 'style', 'noscript', 'template'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self._in_title = False
        self._skip = 0
        self.text = []
        self.links = []
        self.images = []
        self.forms = []
        self.headings = []
        self._heading = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self._skip += 1
        elif tag == 'title':
            self._in_title = True
        elif tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        elif tag == 'img':
            self.images.append({'src': normalize_src(a.get('src')), 'alt': a.get('alt', '')})
        elif tag == 'form':
            self.forms.append({'action': a.get('action', ''), 'method': (a.get('method') or 'get').lower(),
                               'fields': []})
        elif tag in ('input', 'select', 'textarea') and self.forms and a.get('name'):
            if a.get('name') != 'csrfmiddlewaretoken':
                self.forms[-1]['fields'].append({'name': a['name'], 'type': a.get('type', tag)})
        elif tag in ('h1', 'h2', 'h3'):
            self._heading = []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif tag == 'title':
            self._in_title = False
        elif tag in ('h1', 'h2', 'h3') and self._heading is not None:
            self.headings.append(_norm_space(''.join(self._heading)))
            self._heading = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
            return
        self.text.append(data)
        if self._heading is not None:
            self._heading.append(data)


def html_summary(response):
    parser = _PageParser()
    parser.feed(response.content.decode('utf-8'))
    text = OPEN_STATUS_RE.sub('<OPEN_STATUS>', _norm_space(' '.join(parser.text)))
    return {
        'status': response.status_code,
        'title': _norm_space(parser.title),
        'headings': parser.headings,
        'text': text,
        'links': parser.links,
        'images': parser.images,
        'forms': parser.forms,
    }


def load_golden(name):
    path = os.path.join(GOLDEN_DIR, name)
    if not os.path.exists(path):
        raise AssertionError(f'기대값 파일이 없다: {path} (옛 판에서 BAKERY_RECORD=1 로 기록한다)')
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save_golden(name, data):
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(os.path.join(GOLDEN_DIR, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n')


def assert_subset(testcase, expected, actual, path='$'):
    """기대값의 키와 값은 모두 그대로 있어야 한다. 새 판이 '덧붙인' 키는 허용한다(API 호환)."""
    if isinstance(expected, dict):
        testcase.assertIsInstance(actual, dict, path)
        for k, v in expected.items():
            testcase.assertIn(k, actual, f'{path}.{k} 가 사라졌다')
            assert_subset(testcase, v, actual[k], f'{path}.{k}')
    elif isinstance(expected, list):
        testcase.assertIsInstance(actual, list, path)
        testcase.assertEqual(len(expected), len(actual), f'{path} 길이가 다르다')
        for i, (e, a) in enumerate(zip(expected, actual)):
            assert_subset(testcase, e, a, f'{path}[{i}]')
    else:
        testcase.assertEqual(expected, actual, path)


def unescaped(response):
    return unescape(response.content.decode('utf-8'))


class BaselineTestCase(SimpleTestCase):
    """기준 DB 복사본을 그대로 쓴다(트랜잭션 되돌리기·DB 비우기 없음)."""
    databases = '__all__'
    maxDiff = None
