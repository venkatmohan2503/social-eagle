"""Run with: python -m unittest test_api.py"""
import unittest
from fastapi.testclient import TestClient

from main import app, get_grade, students


class GradeManagerTests(unittest.TestCase):
    def setUp(self):
        students.clear()
        self.client = TestClient(app)

    def test_grade_boundaries(self):
        for mark, expected in [
            (0, "E"), (59.9, "E"), (60, "D"), (69.9, "D"), (70, "C"),
            (79.9, "C"), (80, "B"), (89.9, "B"), (90, "A"), (100, "A"),
        ]:
            self.assertEqual(get_grade(mark), expected)

    def test_add_list_summary(self):
        for name, mark in [("Priya", 92), ("Arun", 78), ("Divya", 83), ("Sam", 59)]:
            response = self.client.post("/students", json={"name": name, "mark": mark})
            self.assertEqual(response.status_code, 201)
        records = self.client.get("/students").json()
        self.assertEqual([row["grade"] for row in records], ["A", "C", "B", "E"])
        self.assertEqual(self.client.get("/students/summary").json(), {
            "count": 4, "average": 78.0, "highest": 92.0, "lowest": 59.0
        })

    def test_invalid_input(self):
        for name, mark in [(" ", 90), ("", 90), ("Arun", -1), ("Arun", 101)]:
            self.assertEqual(
                self.client.post("/students", json={"name": name, "mark": mark}).status_code,
                422,
            )
        self.assertEqual(self.client.get("/students").json(), [])

    def test_empty_summary(self):
        self.assertEqual(self.client.get("/students/summary").json(), {
            "count": 0, "average": None, "highest": None, "lowest": None
        })


if __name__ == "__main__":
    unittest.main()
