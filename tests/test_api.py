"""외부 연동 API(/api/v2/): 기존 응답의 키와 값이 모두 그대로다(새 키를 덧붙이는 것은 허용)."""
from .snapshot import RECORD, BaselineTestCase, assert_subset, load_golden, save_golden


def _get_all(client, endpoint):
    """목록 API를 쪽(limit 20)마다 끝까지 받는다."""
    pages, offset = {}, 0
    while True:
        path = f'/api/v2/{endpoint}/?limit=20&offset={offset}'
        data = client.get(path).json()
        pages[path] = data
        offset += 20
        if offset >= data['meta']['total_count']:
            return pages


class ApiTests(BaselineTestCase):
    def _check(self, golden_name, responses):
        if RECORD:
            save_golden(golden_name, responses)
        golden = load_golden(golden_name)
        self.assertEqual(sorted(golden), sorted(responses), '요청 경로 목록이 다르다')
        for path, expected in golden.items():
            with self.subTest(path=path):
                assert_subset(self, expected, responses[path])

    def _details(self, endpoint, listing):
        out = {}
        for page in listing.values():
            for item in page['items']:
                path = f'/api/v2/{endpoint}/{item["id"]}/'
                response = self.client.get(path)
                out[path] = {'status': response.status_code, 'body': response.json()}
        return out

    def test_pages_list_and_detail(self):
        listing = _get_all(self.client, 'pages')
        self._check('api_pages.json', {**listing, **self._details('pages', listing)})

    def test_images_list_and_detail(self):
        listing = _get_all(self.client, 'images')
        self._check('api_images.json', {**listing, **self._details('images', listing)})

    def test_documents_list(self):
        self._check('api_documents.json', _get_all(self.client, 'documents'))

    def test_filtered_queries(self):
        paths = [
            '/api/v2/pages/?type=blog.BlogPage&fields=*',
            '/api/v2/pages/?type=breads.BreadPage&fields=*&limit=20',
            '/api/v2/pages/?type=breads.BreadPage&fields=no_such_field',  # 잘못된 요청은 400
            '/api/v2/pages/?type=locations.LocationPage&fields=*',
            '/api/v2/pages/?search=bread',
            '/api/v2/pages/?child_of=3&order=title',
        ]
        responses = {}
        for path in paths:
            r = self.client.get(path)
            responses[path] = {'status': r.status_code, 'body': r.json()}
        self._check('api_filtered.json', responses)
