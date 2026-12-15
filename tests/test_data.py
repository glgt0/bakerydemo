"""DB 데이터: 마이그레이션 뒤에도 행 수와 주요 값이 그대로다."""
from django.apps import apps

from .snapshot import RECORD, BaselineTestCase, load_golden, save_golden

COUNTED_MODELS = [
    'wagtailcore.Page', 'wagtailcore.Site', 'wagtailimages.Image', 'wagtaildocs.Document',
    'taggit.Tag', 'auth.User', 'auth.Group',
    'base.People', 'base.FooterText', 'base.StandardPage', 'base.HomePage', 'base.GalleryPage',
    'base.FormField', 'base.FormPage',
    'blog.BlogPeopleRelationship', 'blog.BlogPageTag', 'blog.BlogPage', 'blog.BlogIndexPage',
    'breads.Country', 'breads.BreadIngredient', 'breads.BreadType', 'breads.BreadPage',
    'breads.BreadsIndexPage',
    'locations.LocationOperatingHours', 'locations.LocationsIndexPage', 'locations.LocationPage',
]


class DataTests(BaselineTestCase):
    def test_row_counts_are_unchanged(self):
        actual = {label: apps.get_model(label).objects.count() for label in COUNTED_MODELS}
        if RECORD:
            save_golden('counts.json', actual)
        self.assertEqual(load_golden('counts.json'), actual)

    def test_images_keep_their_files_and_sizes(self):
        Image = apps.get_model('wagtailimages', 'Image')
        actual = [
            {'id': i.pk, 'title': i.title, 'file': i.file.name, 'width': i.width, 'height': i.height,
             'focal': [i.focal_point_x, i.focal_point_y, i.focal_point_width, i.focal_point_height]}
            for i in Image.objects.order_by('pk')]
        if RECORD:
            save_golden('images.json', actual)
        self.assertEqual(load_golden('images.json'), actual)

    def test_site_settings_are_unchanged(self):
        Site = apps.get_model('wagtailcore', 'Site')
        actual = [{'hostname': s.hostname, 'port': s.port, 'root_page_id': s.root_page_id,
                   'is_default_site': s.is_default_site, 'site_name': s.site_name}
                  for s in Site.objects.order_by('pk')]
        if RECORD:
            save_golden('sites.json', actual)
        self.assertEqual(load_golden('sites.json'), actual)
