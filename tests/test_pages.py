"""유저 화면: 모든 공개 페이지와 부가 경로가 업그레이드 전과 같은 내용을 낸다."""
import re
from datetime import datetime

from django.apps import apps

from .snapshot import RECORD, BaselineTestCase, html_summary, load_golden, save_golden

# 페이지 트리 밖의 유저 경로(태그 모음, 쪽 넘김, 검색, 404)
EXTRA_PATHS = [
    '/blog/tags/',
    '/breads/?page=2',
    '/search/?q=bread',
    '/search/?q=york',
    '/search/?q=baking',
    '/search/?q=',
    '/search/?q=zzzz-nothing',
    '/search/?q=bread&page=2',
    '/no-such-page/',
]


def page_inventory():
    Page = apps.get_model('wagtailcore', 'Page')
    rows = []
    for p in Page.objects.filter(depth__gt=1).order_by('path'):
        rows.append({
            'id': p.id,
            'title': p.title,
            'slug': p.slug,
            'live': p.live,
            'url': p.url,
            'type': f'{p.content_type.app_label}.{p.content_type.model}',
        })
    return rows


def tag_paths():
    Tag = apps.get_model('taggit', 'Tag')
    return [f'/blog/tags/{t.slug}/' for t in Tag.objects.order_by('slug')]


class PageInventoryTests(BaselineTestCase):
    def test_page_tree_is_unchanged(self):
        actual = page_inventory()
        if RECORD:
            save_golden('page_inventory.json', actual)
        self.assertEqual(load_golden('page_inventory.json'), actual)


class PublicPagesTests(BaselineTestCase):
    def test_every_public_path_renders_the_same(self):
        if RECORD:
            paths = [r['url'] for r in page_inventory() if r['live']] + tag_paths() + EXTRA_PATHS
            save_golden('pages.json', {path: html_summary(self.client.get(path)) for path in paths})
        golden = load_golden('pages.json')
        for path, expected in golden.items():
            with self.subTest(path=path):
                self.assertEqual(expected, html_summary(self.client.get(path)))

    def test_sitemap_lists_the_same_urls(self):
        response = self.client.get('/sitemap.xml')
        actual = {
            'status': response.status_code,
            'locs': re.findall(r'<loc>(.*?)</loc>', response.content.decode('utf-8')),
        }
        if RECORD:
            save_golden('sitemap.json', actual)
        self.assertEqual(load_golden('sitemap.json'), actual)


class LocationOpenStatusTests(BaselineTestCase):
    """매장 페이지의 '지금 영업 중' 문구는 지금 시각과 영업시간 표로 정해진다."""

    def test_open_status_follows_operating_hours(self):
        LocationPage = apps.get_model('locations', 'LocationPage')
        Hours = apps.get_model('locations', 'LocationOperatingHours')
        for loc in LocationPage.objects.filter(live=True):
            with self.subTest(location=loc.title):
                now = datetime.now()
                is_open = Hours.objects.filter(
                    location_id=loc.pk, day=now.strftime('%a').upper(),
                    opening_time__lte=now.time(), closing_time__gte=now.time()).exists()
                expected = ('This location is currently open' if is_open
                            else 'Sorry, this location is currently closed')
                self.assertContains(self.client.get(loc.url), expected)

    def test_both_open_and_closed_messages(self):
        """영업시간 표를 잠시 바꿔 '영업 중'과 '닫음' 두 갈래를 모두 확인하고 되돌린다."""
        LocationPage = apps.get_model('locations', 'LocationPage')
        Hours = apps.get_model('locations', 'LocationOperatingHours')
        loc = LocationPage.objects.filter(live=True).order_by('pk').first()
        rows = list(Hours.objects.filter(location_id=loc.pk))
        saved = [(r.pk, r.day, r.opening_time, r.closing_time) for r in rows]
        today = datetime.now().strftime('%a').upper()
        try:
            Hours.objects.filter(pk=rows[0].pk).update(
                day=today, opening_time='00:00:00', closing_time='23:59:59')
            self.assertContains(self.client.get(loc.url), 'This location is currently open')
            Hours.objects.filter(location_id=loc.pk).update(day='XXX')
            self.assertContains(self.client.get(loc.url), 'Sorry, this location is currently closed')
        finally:
            for pk, day, opening, closing in saved:
                Hours.objects.filter(pk=pk).update(day=day, opening_time=opening, closing_time=closing)
