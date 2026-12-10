# SPDX-License-Identifier: GPL-3.0-or-later
import unittest
from tools.replay_lab import reference_crc, run


class ReplayTests(unittest.TestCase):
    def test_crc_reference(self):
        self.assertEqual(reference_crc(b"123456789"), 0x6f91)

    def test_clean_and_sequence_wrap(self):
        self.assertEqual(run(1024, drop=0, corrupt=0)["decoded"], 1024)

    def test_faults(self):
        for seed in range(10):
            result = run(1000, seed)
            self.assertTrue(result["matches_reference"])
            self.assertEqual(result["generated"], result["dropped"] +
                             result["corrupted"] + result["expected_valid"])

    def test_all_lost(self):
        self.assertEqual(run(100, drop=1, corrupt=0)["decoded"], 0)
        self.assertEqual(run(100, drop=0, corrupt=1)["decoded"], 0)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            run(0)
        with self.assertRaises(ValueError):
            run(drop=0.8, corrupt=0.5)
