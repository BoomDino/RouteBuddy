import unittest
from unittest.mock import patch

import cabpool_5_methods as cabpool


class PlaceCatalogTests(unittest.TestCase):
    def setUp(self):
        self.app = cabpool.CabPool()

    def test_supplied_catalog_contains_one_thousand_numbered_places(self):
        self.assertEqual(list(self.app.catalog), list(range(1, 1001)))
        self.assertTrue(all(place["distance_km"] is not None
                            for place in self.app.catalog.values()))

    def test_finds_catalog_place_by_number_and_city_name(self):
        self.assertEqual(self.app.choose_catalog_place("1")["name"],
                         "Indira Gandhi International Airport (IGI) - Terminal 1, New Delhi")
        self.assertEqual(self.app.choose_catalog_place("Noida")["name"],
                         "Noida, Uttar Pradesh")

    def test_returns_no_match_for_place_outside_catalog(self):
        self.assertIsNone(self.app.choose_catalog_place("Atlantis"))

    def test_unknown_place_prompts_again(self):
        answers = ["Alice", "Atlantis", "1", "08:30", "20"]
        with patch("builtins.input", side_effect=answers):
            self.app.take_input()
        self.assertEqual(len(self.app.requests), 1)
        self.assertEqual(self.app.requests[0]["destination"], self.app.catalog[1]["name"])

    def test_catalog_reads_whole_kilometre_distance(self):
        place = self.app.choose_catalog_place("251")
        self.assertEqual(place["distance_km"], 51.0)
        self.assertEqual(self.app.resolve_destination("251"),
                         (place["name"], place["distance_km"],
                          "catalog (OpenStreetMap route)"))

    def test_catalog_distance_resolves_by_name_and_number(self):
        place = self.app.choose_catalog_place("Agra, Uttar Pradesh")
        self.assertGreater(place["distance_km"], 0)
        for query in (place["name"], str(place["number"])):
            self.assertEqual(self.app.resolve_destination(query),
                             (place["name"], place["distance_km"],
                              "catalog (OpenStreetMap route)"))


class FareCalculationTests(unittest.TestCase):
    def test_fare_uses_distance_and_rate_then_splits_between_passengers(self):
        app = cabpool.CabPool(fare_per_km=10)
        app.requests = [
            {"name": "A", "destination": "Noida", "distance_km": 20.0,
             "distance_source": "manual", "time": 600, "flex": 30},
            {"name": "B", "destination": "Noida", "distance_km": 20.0,
             "distance_source": "manual", "time": 610, "flex": 30},
        ]

        app.match_requests()
        total_saved = app.calculate_fares()
        cab = app.cabs[0]

        self.assertEqual(cab["cab_fare"], 200.0)
        self.assertEqual(cab["per_person"], 100.0)
        self.assertEqual(cab["saved_per_person"], 100.0)
        self.assertEqual(total_saved, 200.0)

    def test_single_request_remains_unmatched(self):
        app = cabpool.CabPool()
        app.requests = [
            {"name": "A", "destination": "Noida", "distance_km": 20.0,
             "distance_source": "manual", "time": 600, "flex": 30},
        ]
        app.match_requests()
        self.assertEqual(app.cabs, [])
        self.assertEqual([item["name"] for item in app.unmatched], ["A"])


if __name__ == "__main__":
    unittest.main()
