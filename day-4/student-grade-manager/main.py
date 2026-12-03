"""FastAPI backend for the Student Grade Manager."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Student Grade Manager API")

# This list stays in memory while the API server is running.
students = []


class StudentInput(BaseModel):
    name: str = Field(min_length=1)
    mark: float = Field(ge=0, le=100)


def get_grade(mark: float) -> str:
    """Use the grading scale from the Day 2 assignment."""
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"


@app.post("/students", status_code=201)
def add_student(student: StudentInput):
    name = student.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Name cannot be blank.")

    record = {
        "name": name,
        "mark": student.mark,
        "grade": get_grade(student.mark),
    }
    students.append(record)
    return record


@app.get("/students")
def get_students():
    return students


@app.get("/students/summary")
def get_summary():
    if not students:
        return {"count": 0, "average": None, "highest": None, "lowest": None}

    marks = [student["mark"] for student in students]
    return {
        "count": len(marks),
        "average": round(sum(marks) / len(marks), 2),
        "highest": max(marks),
        "lowest": min(marks),
    }
