"""Receipt-state conflicts must not override a validated pre-claim state."""

import unittest

from support import assess, evidence


class ReceiptVersionChecks(unittest.TestCase):
    def test_matching_losing_version_preserves_the_existing_winner_source(self):
        record = evidence(True)
        winner, loser = record["race"]["submissions"]
        self.assertNotIn("receipt", winner)
        self.assertNotIn("version", record["handoffs"][1]["receipt"])
        self.assertEqual(loser["receipt"]["version"], record["handoffs"][1]["claim"]["version"])
        self.assertEqual(assess(record)["verdict"], "PASS")

    def test_conflicting_or_noninteger_losing_receipt_version_holds(self):
        version = evidence(True)["handoffs"][1]["claim"]["version"]
        for supplied in (version + 1, str(version), float(version), True, None):
            record = evidence(True)
            self.assertEqual(assess(record)["verdict"], "PASS")
            record["race"]["submissions"][1]["receipt"]["version"] = supplied
            with self.subTest(supplied=supplied):
                self.assertEqual(assess(record)["verdict"], "HOLD")

    def test_supplied_winner_receipt_version_must_match_the_same_state(self):
        version = evidence(True)["handoffs"][1]["claim"]["version"]
        for supplied, expected in ((version, "PASS"), (version + 1, "HOLD")):
            record = evidence(True)
            self.assertEqual(assess(record)["verdict"], "PASS")
            record["handoffs"][1]["receipt"]["version"] = supplied
            with self.subTest(supplied=supplied):
                self.assertEqual(assess(record)["verdict"], expected)


if __name__ == "__main__":
    unittest.main()
