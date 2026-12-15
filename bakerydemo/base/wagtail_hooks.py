from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from bakerydemo.breads.models import Country, BreadIngredient, BreadType
from bakerydemo.base.models import People, FooterText

"""
N.B. To see what icons are available for use in Wagtail menus and StreamField block types,
enable the styleguide in settings:

INSTALLED_APPS = (
   ...
   'wagtail.contrib.styleguide',
   ...
)

or see https://docs.wagtail.org/en/stable/advanced_topics/icons.html
"""


class BreadIngredientViewSet(SnippetViewSet):
    # These viewsets put various models into the custom "Bread Categories" menu item
    # rather than under the default Snippets section.
    model = BreadIngredient
    search_fields = ('name', )


class BreadTypeViewSet(SnippetViewSet):
    model = BreadType
    search_fields = ('title', )


class BreadCountryViewSet(SnippetViewSet):
    model = Country
    search_fields = ('title', )


class BreadSnippetViewSetGroup(SnippetViewSetGroup):
    menu_label = 'Bread Categories'
    menu_icon = 'snippet'  # change as required
    menu_order = 200  # will put in 3rd place (000 being 1st, 100 2nd)
    items = (BreadIngredientViewSet, BreadTypeViewSet, BreadCountryViewSet)


class PeopleViewSet(SnippetViewSet):
    model = People
    menu_label = 'People'  # ditch this to use verbose_name_plural from model
    menu_icon = 'group'  # change as required
    list_display = ('first_name', 'last_name', 'job_title', 'thumb_image')
    list_filter = ('job_title', )
    search_fields = ('first_name', 'last_name', 'job_title')


class FooterTextViewSet(SnippetViewSet):
    model = FooterText
    search_fields = ('body',)


class BakerySnippetViewSetGroup(SnippetViewSetGroup):
    menu_label = 'Bakery Misc'
    menu_icon = 'cog'  # change as required
    menu_order = 300  # will put in 4th place (000 being 1st, 100 2nd)
    items = (PeopleViewSet, FooterTextViewSet)


# When using a SnippetViewSetGroup class to group several SnippetViewSet classes together,
# you only need to register the SnippetViewSetGroup class with Wagtail:
register_snippet(BreadSnippetViewSetGroup)
register_snippet(BakerySnippetViewSetGroup)
