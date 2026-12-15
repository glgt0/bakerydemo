"""관리자(편집자) 기능: 로그인, 페이지 편집 화면, 스니펫·분류 목록, 이미지·폼 관리.

관리자 화면의 HTML 모양은 Wagtail 판마다 바뀌므로 '열리는가, 내 데이터가 보이는가'만 본다.
"""
from django.apps import apps

from .snapshot import RECORD, BaselineTestCase, load_golden, save_golden, unescaped
from .test_pages import page_inventory

ADMIN_USER, ADMIN_PASSWORD = 'admin', 'changeme'

# 메뉴로 관리하는 모델. 관리자 URL은 ModelAdmin(옛 판) 또는 스니펫 뷰셋(새 판) 중 하나다.
MANAGED_MODELS = ['breads.BreadIngredient', 'breads.BreadType', 'breads.Country',
                  'base.People', 'base.FooterText']


def inventory():
    # 기록 모드에서는 test_pages 보다 먼저 돌 수 있으므로 DB에서 바로 읽는다.
    return page_inventory() if RECORD else load_golden('page_inventory.json')


def candidate_listing_urls(label):
    app, model = label.lower().split('.')
    return [f'/admin/{app}/{model}/', f'/admin/snippets/{app}/{model}/']


class AdminLoginTests(BaselineTestCase):
    def test_login_with_existing_credentials(self):
        response = self.client.post('/admin/login/', {'username': ADMIN_USER, 'password': ADMIN_PASSWORD})
        self.assertEqual(302, response.status_code)
        dashboard = self.client.get('/admin/')
        self.assertEqual(200, dashboard.status_code)
        self.assertTrue(dashboard.wsgi_request.user.is_authenticated)

    def test_wrong_password_is_rejected(self):
        response = self.client.post('/admin/login/', {'username': ADMIN_USER, 'password': 'wrong'})
        self.assertEqual(200, response.status_code)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_admin_requires_login(self):
        self.assertEqual(302, self.client.get('/admin/').status_code)


class AdminEditorTests(BaselineTestCase):
    def setUp(self):
        self.assertTrue(self.client.login(username=ADMIN_USER, password=ADMIN_PASSWORD))

    def test_every_page_opens_in_the_editor(self):
        for row in inventory():
            with self.subTest(page=row['url']):
                response = self.client.get(f'/admin/pages/{row["id"]}/edit/')
                self.assertEqual(200, response.status_code)
                self.assertIn(row['title'], unescaped(response))

    def test_page_explorer_lists_children(self):
        rows = inventory()
        home = next(r for r in rows if r['url'] == '/')
        response = self.client.get(f'/admin/pages/{home["id"]}/')
        self.assertEqual(200, response.status_code)
        body = unescaped(response)
        for row in rows:
            if row['url'] and row['url'].count('/') == 2 and row['url'] != '/':  # 홈 바로 아래
                self.assertIn(row['title'], body)

    def test_admin_page_search(self):
        response = self.client.get('/admin/pages/search/?q=anadama')
        self.assertEqual(200, response.status_code)
        self.assertIn('Anadama', unescaped(response))

    def test_managed_model_listings_show_every_record(self):
        if RECORD:
            save_golden('admin_listings.json', {
                label: sorted(str(o) for o in apps.get_model(label).objects.all())
                for label in MANAGED_MODELS})
        for label, names in load_golden('admin_listings.json').items():
            with self.subTest(model=label):
                body = ''
                for url in candidate_listing_urls(label):
                    first = self.client.get(url)
                    if first.status_code != 200:
                        continue
                    body = unescaped(first)
                    for p in range(2, 6):
                        more = self.client.get(f'{url}?p={p}')
                        if more.status_code == 200:
                            body += unescaped(more)
                    break
                self.assertTrue(body, f'{label} 목록 화면이 열리지 않는다')
                for name in names:
                    self.assertIn(name, body)

    def test_media_and_form_admin_screens_open(self):
        FormPage = apps.get_model('base', 'FormPage')
        form_page = FormPage.objects.get()
        for url in ['/admin/images/', '/admin/documents/', '/admin/forms/',
                    f'/admin/forms/submissions/{form_page.pk}/', '/admin/users/', '/admin/snippets/']:
            with self.subTest(url=url):
                self.assertEqual(200, self.client.get(url).status_code)

    def test_image_edit_screens_open(self):
        Image = apps.get_model('wagtailimages', 'Image')
        for image in Image.objects.order_by('pk')[:5]:
            with self.subTest(image=image.title):
                response = self.client.get(f'/admin/images/{image.pk}/')
                self.assertEqual(200, response.status_code)
                self.assertIn(image.title, unescaped(response))
