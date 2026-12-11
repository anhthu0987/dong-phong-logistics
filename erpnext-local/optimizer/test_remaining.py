import unittest
from remaining import optimize_remaining


class RemainingRouteTests(unittest.TestCase):
    def solve(self, specs, capacity=2, onboard=0, picked=()):
        stops = [dict(id=str(i), kind=kind, order=order, weight=1, earliest=0,
                      latest=deadline, service=5) for i, (kind, order, deadline) in enumerate(specs)]
        n = len(stops)+2
        matrix = [[0 if i == j else 10 for j in range(n)] for i in range(n)]
        return optimize_remaining(dict(stops=stops, capacity=capacity, onboard=onboard, picked=picked), matrix)

    def test_onboard_delivery_beats_late_baseline(self):
        result = self.solve([('Pickup','A',100), ('Delivery','A',100), ('Delivery','B',15)], 2, 1, ['B'])
        self.assertEqual(result['sequence'], [3,1,2])
        self.assertEqual([s['load'] for s in result['stops']], [0,1,0])
        self.assertEqual(result['before'][0], 1)
        self.assertEqual(result['after'][0], 0)
        self.assertEqual(result['end'], 55)

    def test_keep_feasible_baseline_on_tie(self):
        result = self.solve([('Pickup','A',100), ('Delivery','A',100), ('Pickup','B',100), ('Delivery','B',100)], 1)
        self.assertEqual(result['sequence'], [1,2,3,4])

    def test_invalid_initial_cargo(self):
        with self.assertRaises(ValueError):
            self.solve([('Delivery','A',15)])
