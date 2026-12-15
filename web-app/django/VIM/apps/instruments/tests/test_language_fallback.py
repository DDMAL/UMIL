from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from VIM.apps.instruments.models import Instrument, Language
from VIM.apps.instruments.utils.language import get_language_or_default


def _empty_solr():
    """A pysolr.Solr stand-in whose searches return no documents."""
    solr = MagicMock()
    solr.search.return_value = MagicMock(docs=[], hits=0, facets={})
    return solr


class LanguageFallbackTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.english = Language.objects.create(
            wikidata_code="en", en_label="English", autonym="English"
        )
        cls.low_german = Language.objects.create(
            wikidata_code="nds", en_label="Low German", autonym="Plattdüütsch"
        )


class GetLanguageOrDefaultTests(LanguageFallbackTestBase):
    def test_known_label_returns_that_language(self):
        self.assertEqual(get_language_or_default("Low German"), self.low_german)

    def test_unknown_label_falls_back_to_default(self):
        self.assertEqual(get_language_or_default("Low"), self.english)

    def test_empty_label_falls_back_to_default(self):
        self.assertEqual(get_language_or_default(None), self.english)
        self.assertEqual(get_language_or_default(""), self.english)


@patch(
    "VIM.apps.instruments.views.instrument_list.InstrumentList._get_contextual_hbs_facets",
    return_value=[],
)
@patch(
    "VIM.apps.instruments.views.instrument_list.pysolr.Solr",
    side_effect=lambda *a, **kw: _empty_solr(),
)
class InstrumentListLanguageTests(LanguageFallbackTestBase):
    url = reverse("instrument-list")

    def test_unknown_language_falls_back_and_is_not_stored(self, *_mocks):
        response = self.client.get(self.url, {"language": "Low"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_language"], self.english)
        self.assertNotIn("active_language_en", self.client.session)

    def test_known_language_with_space_is_stored(self, *_mocks):
        response = self.client.get(self.url, {"language": "Low German"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_language"], self.low_german)
        self.assertEqual(self.client.session["active_language_en"], "Low German")

    def test_dropdown_links_are_url_encoded(self, *_mocks):
        response = self.client.get(self.url)
        self.assertContains(response, 'href="?language=Low%20German"')

    def test_poisoned_session_is_cleared(self, *_mocks):
        session = self.client.session
        session["active_language_en"] = "Low"
        session.save()

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_language"], self.english)
        self.assertNotIn("active_language_en", self.client.session)


class InstrumentDetailLanguageTests(LanguageFallbackTestBase):
    def test_poisoned_session_falls_back_to_default(self):
        Instrument.objects.create(umil_id="UMIL-00001")
        session = self.client.session
        session["active_language_en"] = "Low"
        session.save()

        response = self.client.get(
            reverse("instrument-detail", kwargs={"umil_id": "UMIL-00001"})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_language"], self.english)
