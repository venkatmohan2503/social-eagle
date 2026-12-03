from pydantic import BaseModel
from fastapi import FastAPI

app = FastAPI()
class Person(BaseModel):
    first_name: str
    last_name: str
    gender: str

@app.post("/people")
def create_person(person: Person):
    return {"message": "Person received", "person": person}