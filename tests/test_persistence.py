import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import cabpool_5_methods as app


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'requests.csv'
        for name, value in [('SCRIPT_DIR', self.directory.name), ('REQUESTS_FILE', str(self.path))]:
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.request = dict(name='Asha', destination='Airport, Delhi',
                            destination_input='1', distance_km=58.0, time=510)

    def test_missing_and_round_trip(self):
        self.assertEqual(app.load_requests(), [])
        app.save_requests([self.request])
        self.assertEqual(app.load_requests(), [self.request])
        self.assertIn('08:30', self.path.read_text())

    def test_legacy_csv(self):
        self.path.write_text('name,destination,distance_km,distance_source,time,flexibility\nAsha,Airport,58,catalog,08:30,60\n')
        rows = app.load_requests()
        self.assertEqual(rows[0]['destination_input'], 'airport')
        self.assertEqual(rows[0]['time'], 510)
        app.save_requests(rows)
        self.assertEqual(app.load_requests(), rows)

    def test_invalid_data_is_preserved(self):
        for data in ['wrong,header\n', 'name,destination,distance_km,time\nAsha,Airport,nan,08:30\n', 'name,destination,distance_km,time\nAsha,Airport,58,24:00\n']:
            self.path.write_text(data)
            with self.assertRaises(ValueError):
                app.load_requests()
            self.assertEqual(self.path.read_text(), data)

    def test_replace_failure_preserves_previous_file(self):
        app.save_requests([self.request])
        before = self.path.read_bytes()
        with patch.object(app.os, 'replace', side_effect=OSError('disk error')):
            with self.assertRaises(OSError):
                app.save_requests([])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(Path(self.directory.name).glob('.requests-*.tmp')), [])

    def test_input_does_not_confirm_failed_save(self):
        requests = []
        with patch('builtins.input', side_effect=['Asha', '1', '08:30']), patch.object(app, 'save_requests', side_effect=OSError('disk error')), patch('builtins.print') as output:
            app.take_input(requests, {1: {'name': 'Airport', 'distance_km': 58.0}})
        self.assertEqual(requests, [])
        self.assertTrue(any('Request not added' in str(call) for call in output.call_args_list))

    def test_restart_from_different_working_directory(self):
        source = Path(app.__file__).parent
        for filename in ['cabpool_5_methods.py', 'places_within_400_km_of_bennett_university.txt']:
            shutil.copy(source / filename, Path(self.directory.name) / filename)
        command = [sys.executable, str(Path(self.directory.name) / 'cabpool_5_methods.py')]
        first = subprocess.run(command, input='1\nAsha\n1\n08:30\n', text=True, capture_output=True, cwd='/tmp', check=True)
        self.assertIn('Request added and saved', first.stdout)
        second = subprocess.run(command, input='2\n0\n', text=True, capture_output=True, cwd='/tmp', check=True)
        self.assertIn('Loaded 1 saved request(s)', second.stdout)
        self.assertIn('Asha', second.stdout)
        self.assertIn('08:30', second.stdout)


if __name__ == '__main__':
    unittest.main()
