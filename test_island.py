import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import island


def payload(first, last, count):
    weeks, day = [], first
    while day <= last:
        weekday = day.isoweekday() % 7
        if not weeks or weekday == 0:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append({"date": day.isoformat(), "weekday": weekday, "contributionCount": count(day)})
        day += timedelta(1)
    total = sum(d["contributionCount"] for w in weeks for d in w["contributionDays"])
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"totalContributions": total, "weeks": weeks}}}}}


class IslandTest(unittest.TestCase):
    def draw(self, *args):
        total, days = island.calendar(payload(*args))
        drawn = dict(island.pictures(total, days))
        self.assertEqual(len(drawn), 4)
        for svg in drawn.values():
            ET.fromstring(svg)
            self.assertLess(len(svg), 250_000)
            self.assertNotIn("opacity:0", svg)  # nothing may depend on the animation to become visible
        return drawn

    def test_empty_year(self):
        self.assertIn("0 contributions in the last year", self.draw(date(2026, 1, 4), date(2027, 1, 2), lambda d: 0)["island-day.svg"])

    def test_one_huge_day(self):
        self.assertIn("5,000", self.draw(date(2026, 1, 4), date(2027, 1, 2), lambda d: 5000 * (d == date(2026, 6, 1)))["island-day.svg"])

    def test_every_day_at_the_top(self):
        self.draw(date(2026, 1, 4), date(2027, 1, 2), lambda d: 99)

    def test_leap_year_and_partial_weeks(self):
        self.draw(date(2028, 1, 5), date(2029, 1, 3), lambda d: d.day)

    def test_levels(self):
        self.assertEqual([island.level(n) for n in (0, 1, 4, 5, 10, 20, 32, 45, 999)], [0, 1, 1, 2, 3, 4, 5, 6, 6])

    def test_an_error_answer_raises(self):
        with self.assertRaises(ValueError):
            island.calendar({"data": {"user": None}, "errors": [{"message": "no"}]})

    def test_same_data_draws_the_same_picture(self):
        args = (date(2026, 1, 4), date(2027, 1, 2), lambda d: d.day)
        self.assertEqual(self.draw(*args), self.draw(*args))


if __name__ == "__main__":
    unittest.main()
