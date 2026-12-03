from pathlib import Path
import importlib.util
import json
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('processor', Path(__file__).resolve().parents[1] / 'scripts/procesar_gpx.py')
processor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(processor)


class ProcessingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'config').mkdir()
        (self.root / 'config/fuentes.json').write_text('{}')
        (self.root / 'datos/salida').mkdir(parents=True)

    def gpx(self, contents):
        path = self.root / 'datos/salida/test.gpx'
        path.write_text(contents, encoding='utf-8')
        return path

    def features(self):
        return json.loads((self.root / 'site/datos.geojson').read_text(encoding='utf-8'))['features']

    def test_separate_segments_and_correct_coordinate_order(self):
        self.gpx('<gpx><wpt lat="10" lon="-84"><name>Banca</name></wpt><trk>'
                 '<trkseg><trkpt lat="10" lon="-84"/><trkpt lat="11" lon="-85"/></trkseg>'
                 '<trkseg><trkpt lat="12" lon="-86"/><trkpt lat="13" lon="-87"/></trkseg>'
                 '</trk></gpx>')
        result = processor.build(self.root)
        self.assertEqual(result['segmentos'], 2)
        self.assertEqual(self.features()[0]['geometry']['coordinates'], [-84, 10])
        self.assertEqual(self.features()[0]['properties']['categoria'], 'banca')

    def test_namespace_relative_media_and_utc_date(self):
        (self.root / 'datos/salida/foto.jpg').write_bytes(b'test fixture')
        self.gpx('<gpx xmlns="http://www.topografix.com/GPX/1/1">'
                 '<wpt lat="10" lon="-84"><name>Water</name>'
                 '<time>2026-11-30T10:00:00-06:00</time><link href="foto.jpg"/></wpt></gpx>')
        processor.build(self.root)
        props = self.features()[0]['properties']
        self.assertEqual(props['fecha'], '2026-11-30T16:00:00Z')
        self.assertTrue((self.root / 'site' / props['multimedia'][0]['url']).exists())

    def test_invalid_gpx_keeps_previous_output(self):
        self.gpx('<gpx><wpt lat="10" lon="-84"/></gpx>')
        processor.build(self.root)
        before = (self.root / 'site/datos.geojson').read_bytes()
        self.gpx('<gpx><wpt lat="NaN" lon="-84"/></gpx>')
        with self.assertRaises(ValueError):
            processor.build(self.root)
        self.assertEqual(before, (self.root / 'site/datos.geojson').read_bytes())

    def test_path_traversal_and_remote_media_are_omitted(self):
        (self.root / 'outside.jpg').write_bytes(b'private')
        self.gpx('<gpx><wpt lat="10" lon="-84"><link href="../../outside.jpg"/>'
                 '<link href="https://example.com/image.jpg"/></wpt></gpx>')
        result = processor.build(self.root)
        self.assertEqual(result['multimedia'], 0)
        self.assertEqual(len(result['advertencias']), 2)

    def test_regeneration_removes_deleted_capture(self):
        path = self.gpx('<gpx><wpt lat="10" lon="-84"/></gpx>')
        processor.build(self.root)
        path.unlink()
        result = processor.build(self.root)
        self.assertEqual(result['puntos'], 0)
        self.assertEqual(self.features(), [])

    def test_xml_entities_are_rejected(self):
        self.gpx('<!DOCTYPE gpx [<!ENTITY x "text">]><gpx/>')
        with self.assertRaises(ValueError):
            processor.build(self.root)


if __name__ == '__main__':
    unittest.main()
