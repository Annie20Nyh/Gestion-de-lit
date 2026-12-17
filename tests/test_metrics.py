import unittest
from datetime import datetime, timedelta

from hospital_occupancy.models.hospital_model import occupancy_rate, overlap_hours


class OccupancyCalculationTests(unittest.TestCase):
    """Vérifie les calculs purs sans dépendre d'une instance MySQL."""

    def test_rate_uses_operational_capacity(self):
        """Le taux est calculé sur le nombre de lits opérationnels."""
        self.assertEqual(occupancy_rate(3, 5), 60.0)

    def test_zero_operational_capacity_is_not_calculable(self):
        """Une capacité nulle ne provoque pas de division par zéro."""
        self.assertIsNone(occupancy_rate(0, 0))

    def test_period_overlap_is_clipped_to_requested_window(self):
        """La durée retenue est limitée à l'intervalle de l'analyse."""
        start = datetime(2026, 1, 1, 8)
        end = datetime(2026, 1, 1, 20)
        movement_start = start - timedelta(hours=4)
        movement_end = end + timedelta(hours=3)
        self.assertEqual(overlap_hours(movement_start, movement_end, start, end), 12)

    def test_non_overlapping_intervals_have_zero_hours(self):
        """Deux intervalles disjoints ont une durée commune nulle."""
        start = datetime(2026, 1, 1, 8)
        end = start + timedelta(hours=1)
        self.assertEqual(overlap_hours(end, end + timedelta(hours=2), start, end), 0)


if __name__ == "__main__":
    unittest.main()
