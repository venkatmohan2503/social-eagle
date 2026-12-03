"""Tests for the Streamlit results table."""
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest


class StudentResultsTests(unittest.TestCase):
    def test_marks_are_displayed_with_one_decimal_place(self):
        students = [
            {"name": "Zero", "mark": 0, "grade": "E"},
            {"name": "Fraction", "mark": 89.96, "grade": "B"},
            {"name": "Maximum", "mark": 100, "grade": "A"},
        ]
        summary = {"count": 3, "average": 63.32, "highest": 100, "lowest": 0}
        responses = [Mock(json=Mock(return_value=value)) for value in (students, summary)]

        with patch("requests.get", side_effect=responses):
            app = AppTest.from_file(str(Path(__file__).with_name("grade_app.py"))).run()

        self.assertFalse(app.exception)
        self.assertEqual(app.table[0].value["Mark"].tolist(), ["0.0", "90.0", "100.0"])


if __name__ == "__main__":
    unittest.main()
