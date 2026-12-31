"""Offline tests for the Galileo UVS index loader."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from galileo_uv import download_observation, load_uvs_index, parse_uvs_index, product_label_url

INDEX = (
    "URN, START_TIME, STOP_TIME, TARGET,FILE_NAME,FILE_SIZE(MB)\r\r\n"
    "urn:test:europa,1996-11-04T16:06:45.029Z,1996-11-04T16:36:04.361Z,EUROPA,example.lbl,0.028\r\r\n"
    "urn:test:jupiter,1996-11-03T00:00:00Z,1996-11-03T01:00:00Z,JUPITER,other.lbl,0.04\r\r\n"
)


class UVSIndexTests(unittest.TestCase):
    def test_parse_and_filter(self):
        self.assertEqual(len(parse_uvs_index(INDEX)), 2)
        entries = parse_uvs_index(INDEX, target=" europa ")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].file_name, "example.lbl")
        self.assertEqual(entries[0].file_size_mb, 0.028)
        self.assertIsNotNone(entries[0].start_time.tzinfo)
        self.assertEqual(parse_uvs_index(INDEX, target="Io"), [])

    def test_bad_schema_and_time(self):
        with self.assertRaises(ValueError):
            parse_uvs_index("URN,TARGET\n")
        with self.assertRaises(ValueError):
            parse_uvs_index(INDEX.replace("1996-11-04T16:36:04.361Z", "1990-01-01T00:00:00Z"))

    def test_local_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.csv"
            path.write_bytes(INDEX.encode("utf-8-sig"))
            self.assertEqual(len(load_uvs_index(path, target="EUROPA")), 1)

    @patch("galileo_uv.requests.get")
    def test_remote_index(self, get):
        get.return_value = Mock(content=INDEX.encode("utf-8"))
        self.assertEqual(len(load_uvs_index(target="Europa")), 1)
        get.return_value.raise_for_status.assert_called_once()


class UVSDownloadTests(unittest.TestCase):
    label = (b'<Product_Observational xmlns="http://pds.nasa.gov/pds4/pds/v1">'
             b'<File_Area_Observational><File><file_name>EXAMPLE.DAT</file_name></File>'
             b'</File_Area_Observational></Product_Observational>')

    @patch("galileo_uv._fetch_bytes")
    def test_save_pair_and_refuse_overwrite(self, fetch):
        fetch.side_effect = [self.label, b"raw bytes"]
        with tempfile.TemporaryDirectory() as folder:
            label, data = download_observation("EXAMPLE.LBL", folder)
            self.assertEqual(label.read_bytes(), self.label)
            self.assertEqual(data.read_bytes(), b"raw bytes")
            with self.assertRaises(FileExistsError):
                download_observation("EXAMPLE.LBL", folder)
        self.assertEqual(fetch.call_count, 2)

    @patch("galileo_uv._fetch_bytes")
    def test_reject_mismatched_label(self, fetch):
        fetch.return_value = self.label.replace(b"EXAMPLE.DAT", b"OTHER.DAT")
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                download_observation("EXAMPLE.LBL", folder)
            self.assertEqual(list(Path(folder).iterdir()), [])
        with self.assertRaises(ValueError):
            product_label_url("../EXAMPLE.LBL")


if __name__ == "__main__":
    unittest.main()
