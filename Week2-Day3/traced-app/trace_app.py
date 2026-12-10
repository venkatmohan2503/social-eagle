
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o-mini")

prompts = [
    "What is software testing? Explain in one sentence.",

    "Explain the difference between API testing and UI testing with examples.",

    "Create a detailed test strategy for a credit card payment application, including functional testing, integration testing, security testing, test scenarios and risk mitigation."
]

for p in prompts:
 print(llm.invoke(p).content)
