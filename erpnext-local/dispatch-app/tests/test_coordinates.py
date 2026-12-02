import unittest
from dp_dispatch.coordinates import valid_pair


class CoordinatesTest(unittest.TestCase):
    def test_invalid(self):
        for lat,lng in [(None,106),('',106),(0,0),(91,106),(10,181),
                        (float('nan'),106),(10,float('inf')),('bad',106)]:
            with self.subTest(lat=lat,lng=lng):
                self.assertFalse(valid_pair(lat,lng))

    def test_valid_including_equator(self):
        for pair in [(10.7769,106.7009),(0,106),(10,0),('10.8','106.7')]:
            self.assertTrue(valid_pair(*pair))
