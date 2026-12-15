"""문의 폼(/contact-us/): 방문자가 보낸 글이 저장되고 감사 화면이 나온다.

이 테스트는 DB에 제출 1건을 더한다. 테스트 DB는 매번 기준 DB에서 새로 복사하므로 괜찮다.
"""
from django.apps import apps

from .snapshot import RECORD, BaselineTestCase, html_summary, load_golden, save_golden

SAMPLE = {
    'subject': 'Upgrade check',
    'your_name': 'Tester',
    'your_email': 'tester@example.com',
    'purpose': 'Question',
    'body': 'Does the form still work?',
}


class ContactFormTests(BaselineTestCase):
    def test_submission_is_saved_and_thank_you_page_shown(self):
        Submission = apps.get_model('wagtailforms', 'FormSubmission')
        before = Submission.objects.count()

        form = html_summary(self.client.get('/contact-us/'))['forms']
        post_form = next(f for f in form if f['method'] == 'post')
        self.assertEqual(sorted(SAMPLE), sorted(f['name'] for f in post_form['fields']))

        response = self.client.post('/contact-us/', SAMPLE)
        summary = html_summary(response)
        if RECORD:
            save_golden('contact_thanks.json', summary)
        self.assertEqual(load_golden('contact_thanks.json'), summary)

        self.assertEqual(before + 1, Submission.objects.count())
        saved = Submission.objects.order_by('-pk').first()
        data = saved.get_data() if hasattr(saved, 'get_data') else saved.form_data
        for key, value in SAMPLE.items():
            self.assertEqual(value, data[key])

    def test_missing_required_field_is_rejected(self):
        Submission = apps.get_model('wagtailforms', 'FormSubmission')
        before = Submission.objects.count()
        response = self.client.post('/contact-us/', {**SAMPLE, 'your_email': ''})
        self.assertEqual(200, response.status_code)
        # 감사 화면이 아니라 폼이 다시 나온다(이 사이트 템플릿은 오류 문구를 따로 찍지 않는다).
        self.assertTrue(any(f['method'] == 'post' for f in html_summary(response)['forms']))
        self.assertEqual(before, Submission.objects.count())
