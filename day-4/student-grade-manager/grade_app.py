"""Streamlit frontend that calls the FastAPI backend."""
import os

import requests
import streamlit as st

API_URL = os.getenv("GRADE_API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="Student Grade Manager", layout="wide")
st.title("Student Grade Manager")
st.caption("Add students and view class results in real time.")

with st.form("add_student", clear_on_submit=True):
    name_col, mark_col = st.columns(2)
    name = name_col.text_input("Student name")
    mark = mark_col.number_input("Mark", min_value=0.0, max_value=100.0, step=1.0)
    submitted = st.form_submit_button("Add student", type="primary")

if submitted:
    if not name.strip():
        st.warning("Please enter a student name.")
    else:
        try:
            response = requests.post(
                f"{API_URL}/students",
                json={"name": name.strip(), "mark": mark},
                timeout=5,
            )
            response.raise_for_status()
            st.success(f"Added {name.strip()} successfully!")
        except requests.RequestException as exc:
            st.error(f"Could not add student: {exc}")

# On each rerun, fetch the current records from FastAPI rather than creating
# a new local list. FastAPI is the source of truth for this demo.
try:
    response = requests.get(f"{API_URL}/students", timeout=5)
    response.raise_for_status()
    students = response.json()

    response = requests.get(f"{API_URL}/students/summary", timeout=5)
    response.raise_for_status()
    summary = response.json()
except requests.RequestException:
    st.error("Cannot connect to FastAPI. Start it with: uvicorn main:app --reload")
    st.stop()

st.subheader("Class summary")
count_col, avg_col, high_col, low_col = st.columns(4)
count_col.metric("Students", summary["count"])
avg_col.metric("Average", "—" if summary["average"] is None else f'{summary["average"]:.2f}')
high_col.metric("Highest", "—" if summary["highest"] is None else f'{summary["highest"]:g}')
low_col.metric("Lowest", "—" if summary["lowest"] is None else f'{summary["lowest"]:g}')

st.subheader("Student results")
if students:
    rows = [
        {"Name": student["name"], "Mark": f'{student["mark"]:.1f}', "Grade": student["grade"]}
        for student in students
    ]
    st.table(rows)
else:
    st.info("No students yet. Add your first student above.")
