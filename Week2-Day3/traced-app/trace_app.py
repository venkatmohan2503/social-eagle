
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os
load_dotenv()

myapi_key = os.getenv("OPENAI_API_KEY")
my_langsmith_key = os.getenv("LANGSMITH_API_KEY")
llm = ChatOpenAI(model="gpt-4o-mini")

prompts = [
    "What is software testing? Explain in one sentence.",

    "Explain the difference between API testing and UI testing with examples.",

    "Create a detailed test strategy for a credit card payment application, including functional testing, integration testing, security testing, test scenarios and risk mitigation."
]

for p in prompts:
 print(llm.invoke(p).content)
