import unittest
from unittest.mock import patch

import galileo_ui
from galileo_uv import parse_uvs_index


class GalileoBrowserTests(unittest.TestCase):
    def setUp(self):
        self.entry = parse_uvs_index(
            "URN,START_TIME,STOP_TIME,TARGET,FILE_NAME,FILE_SIZE(MB)\n"
            "urn:test,1996-11-04T16:00:00Z,1996-11-04T17:00:00Z,EUROPA,C03A_URT_TEST.LBL,0.1\n"
        )[0]

    def test_browse_and_cache(self):
        cache = {}
        with patch.object(galileo_ui, "load_uvs_index", return_value=[self.entry]) as load, \
             patch.object(galileo_ui, "render_table"), patch.object(galileo_ui, "notice"), \
             patch("builtins.input", side_effect=["", "1", "n", "n", "b", "", "b"]):
            galileo_ui.browse_observations(cache)
            galileo_ui.browse_observations(cache)
        load.assert_called_once_with(target="EUROPA")
        self.assertEqual(cache["EUROPA"], [self.entry])

    def test_label_link(self):
        self.assertTrue(galileo_ui.product_source(self.entry).endswith("C03A_URT_TEST.xml"))
        from dataclasses import replace
        self.assertIsNone(galileo_ui.product_source(replace(self.entry, file_name="../bad.LBL")))


if __name__ == "__main__":
    unittest.main()
