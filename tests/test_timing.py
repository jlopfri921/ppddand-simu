import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from timing import capacity_category, authorize_capacity, effective_duration_seconds, deadline, can_extend

class TimingTests(unittest.TestCase):
    def test_capacity_boundaries(self):
        for count, expected in [(1,"ordinary"),(30,"ordinary"),(31,"administrative"),(33,"administrative"),(34,"exceptional"),(100,"exceptional")]:
            with self.subTest(count=count):
                self.assertEqual(capacity_category(count), expected)
    def test_exception_requires_authorization(self):
        with self.assertRaises(ValueError):
            authorize_capacity(34, 40)
        self.assertEqual(authorize_capacity(40,40,exceptional_authorized=True),"exceptional")
    def test_approved_capacity(self):
        with self.assertRaises(ValueError):
            authorize_capacity(31,30)
        self.assertEqual(authorize_capacity(33,33),"administrative")
    def test_configurable_thresholds(self):
        self.assertEqual(capacity_category(35,32,36),"administrative")
    def test_invalid_capacity(self):
        for count in (0,-1,True,2.5):
            with self.assertRaises(ValueError):
                capacity_category(count)
        with self.assertRaises(ValueError):
            capacity_category(30,33,30)
    def test_individual_duration(self):
        self.assertEqual(effective_duration_seconds(30),1800)
        self.assertEqual(effective_duration_seconds(30,45),2700)
        self.assertEqual(effective_duration_seconds(30,45,300),3000)
    def test_invalid_duration(self):
        for args in [(30,29,0),(30,45,-1),(30,240,1),(0,None,0)]:
            with self.assertRaises(ValueError):
                effective_duration_seconds(*args)
    def test_deadline(self):
        opened=datetime(2026,1,1,9,tzinfo=timezone.utc)
        self.assertEqual(deadline(opened,30,45,300),opened+timedelta(minutes=50))
        with self.assertRaises(ValueError):
            deadline(opened.replace(tzinfo=None),30)
    def test_extension_boundary(self):
        end=datetime(2026,1,1,9,30,tzinfo=timezone.utc)
        self.assertTrue(can_extend(end-timedelta(seconds=1),end,False))
        self.assertFalse(can_extend(end,end,False))
        self.assertFalse(can_extend(end-timedelta(seconds=1),end,True))

if __name__ == "__main__":
    unittest.main()
