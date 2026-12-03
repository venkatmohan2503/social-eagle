# Student Grade Manager — Streamlit + FastAPI

A beginner-friendly full-stack extension of the Week 1 Day 4 assignment.
The PDF requires a single Streamlit file and prohibits FastAPI; this version
is for practicing API integration, not an exact assignment submission.

## Architecture

```
Browser -> Streamlit (grade_app.py) -> HTTP -> FastAPI (main.py)
                                                 |
                                          in-memory list
```

FastAPI validates marks, computes grades and calculates class statistics.
Streamlit collects inputs and presents results. Streamlit reruns its script
when a form is submitted; student data survives those reruns because the API
stores it, rather than a frontend Python list. The API list is shared by
all clients of this local demo and resets when the API process restarts.
There is no authentication or permanent database. Use this locally only.

## Grading scale

A: 90–100; B: 80–below 90; C: 70–below 80; D: 60–below 70;
E: below 60. All marks must be within 0–100.

## Run on macOS

Unzip the project and open its folder in VS Code. In the terminal:

```bash
cd student-grade-manager
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Visit http://127.0.0.1:8000/docs to test the API using Swagger UI.

Open a second terminal in the same project directory:

```bash
source .venv/bin/activate
streamlit run grade_app.py
```

Open http://localhost:8501 in your browser. Add four students and watch the
table and summary update. Keep both terminals running.

## Learning sequence

1. Review `get_grade()` in main.py.
2. Understand the StudentInput model and why marks are validated.
3. Test POST /students in Swagger with {"name": "Priya", "mark": 92}.
4. Test GET /students to confirm the student was stored.
5. Test GET /students/summary to check the metrics.
6. Read grade_app.py to see requests.post and requests.get call the backend.
7. Add students through the Streamlit form and check the results.

## API routes

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /students | Add a student and calculate grade |
| GET | /students | Retrieve all students |
| GET | /students/summary | Get count, average, highest and lowest |

## Test

```bash
python -m unittest test_api.py
```

Example marks: Priya 92, Arun 78, Divya 83, Sam 59.
Expected grades A, C, B, E; average 78; highest 92; lowest 59.
