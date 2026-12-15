from io import StringIO
from unittest.mock import MagicMock, patch

import pysolr
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from VIM.apps.instruments.models import Instrument, InstrumentName, Language

GET_SOLR = "VIM.apps.instruments.management.commands.index_data.get_solr_connection"


def _solr_with_hits(hits):
    solr = MagicMock()
    solr.search.return_value = MagicMock(hits=hits)
    return solr


class IndexDataCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        english = Language.objects.create(
            wikidata_code="en", en_label="English", autonym="English"
        )
        user = User.objects.create_user(username="indexer")
        cls.instrument = Instrument.objects.create(
            umil_id="UMIL-00001",
            wikidata_id="Q6607",
            hornbostel_sachs_class="321.322",
            needs_reindexing=True,
        )
        InstrumentName.objects.create(
            instrument=cls.instrument,
            language=english,
            name="guitar",
            umil_label=True,
            contributor=user,
        )

    def _run(self, *args):
        out, err = StringIO(), StringIO()
        call_command("index_data", *args, stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    def _assert_indexed(self, solr):
        solr.add.assert_called_once()
        docs = solr.add.call_args.args[0]
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["umil_id_s"], "UMIL-00001")
        self.assertEqual(docs[0]["instrument_name_en_ss"], ["guitar"])
        self.instrument.refresh_from_db()
        self.assertFalse(self.instrument.needs_reindexing)

    def test_without_flag_always_indexes(self):
        solr = _solr_with_hits(5)
        with patch(GET_SOLR, return_value=solr):
            self._run()
        solr.search.assert_not_called()
        self._assert_indexed(solr)

    def test_if_empty_skips_when_solr_has_documents(self):
        solr = _solr_with_hits(5)
        with patch(GET_SOLR, return_value=solr):
            out, _ = self._run("--if-empty")
        solr.add.assert_not_called()
        self.assertIn("already has 5 documents", out)

    def test_if_empty_indexes_when_solr_is_empty(self):
        solr = _solr_with_hits(0)
        with patch(GET_SOLR, return_value=solr):
            self._run("--if-empty")
        self._assert_indexed(solr)

    @patch("VIM.apps.instruments.management.commands.index_data.time.sleep")
    def test_if_empty_skips_without_error_when_solr_unreachable(self, sleep):
        solr = MagicMock()
        solr.search.side_effect = pysolr.SolrError("connection refused")
        with patch(GET_SOLR, return_value=solr):
            _, err = self._run("--if-empty", "--wait", "0")
        solr.add.assert_not_called()
        sleep.assert_not_called()
        self.assertIn("unreachable", err)

    @patch("VIM.apps.instruments.management.commands.index_data.time.sleep")
    def test_if_empty_retries_until_solr_is_up(self, sleep):
        solr = MagicMock()
        solr.search.side_effect = [
            pysolr.SolrError("connection refused"),
            MagicMock(hits=0),
        ]
        with patch(GET_SOLR, return_value=solr):
            self._run("--if-empty", "--wait", "60")
        self.assertEqual(solr.search.call_count, 2)
        sleep.assert_called_once()
        self._assert_indexed(solr)
