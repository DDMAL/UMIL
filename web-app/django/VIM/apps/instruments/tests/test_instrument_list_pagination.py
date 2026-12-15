from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from VIM.apps.instruments.models import Language


def _empty_solr():
    """A pysolr.Solr stand-in whose searches return no documents."""
    solr = MagicMock()
    solr.search.return_value = MagicMock(docs=[], hits=0, facets={})
    return solr


@patch(
    "VIM.apps.instruments.views.instrument_list.InstrumentList._get_contextual_hbs_facets",
    return_value=[],
)
@patch(
    "VIM.apps.instruments.views.instrument_list.pysolr.Solr",
    side_effect=lambda *a, **kw: _empty_solr(),
)
class InstrumentListPageParamTests(TestCase):
    url = reverse("instrument-list")

    @classmethod
    def setUpTestData(cls):
        Language.objects.create(
            wikidata_code="en", en_label="English", autonym="English"
        )

    def assert_page_one(self, page_param):
        response = self.client.get(self.url, {"page": page_param})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)

    def test_non_numeric_page_falls_back_to_first_page(self, *_mocks):
        self.assert_page_one("abc")

    def test_empty_page_falls_back_to_first_page(self, *_mocks):
        self.assert_page_one("")

    def test_negative_and_zero_page_fall_back_to_first_page(self, *_mocks):
        self.assert_page_one("-5")
        self.assert_page_one("0")
