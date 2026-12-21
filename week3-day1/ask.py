from functools import lru_cache

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_neo4j import Neo4jGraph, Neo4jVector
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

load_dotenv()

FIND_FACTS = """
MATCH (c:Chunk)-[:MENTIONS]->(e:Entity)
WHERE c.chunk_id IN $ids
MATCH (e)-[r:RELATED]-(:Entity)
RETURN DISTINCT startNode(r).name AS subject, r.type AS relation,
       endNode(r).name AS object
LIMIT 50
"""

prompt = ChatPromptTemplate.from_template(
    "Answer using only the context below. If the answer is not there, "
    "say you don't know.\n\nText:\n{text}\n\nGraph facts:\n{facts}\n\n"
    "Question: {question}"
)

@lru_cache(maxsize=1)
def get_resources():
    graph = Neo4jGraph(refresh_schema=False)
    store = Neo4jVector.from_existing_index(
        OpenAIEmbeddings(model="text-embedding-3-small"), index_name="chunks"
    )
    chain = prompt | ChatOpenAI(model="gpt-6-luna") | StrOutputParser()
    return graph, store, chain


def answer_with_facts(question):
    graph, store, chain = get_resources()
    docs = store.similarity_search(question, k=3)
    ids = [d.metadata["chunk_id"] for d in docs]
    rows = graph.query(FIND_FACTS, params={"ids": ids})
    text = "\n\n".join(d.page_content for d in docs)
    facts = "\n".join(f"{r['subject']} {r['relation']} {r['object']}" for r in rows)
    return chain.invoke({"text": text, "facts": facts, "question": question}), facts


def answer(question):
    response, facts = answer_with_facts(question)
    print("\n--- Facts used ---\n" + facts)
    return response


if __name__ == "__main__":
    while True:
        question = input("\nQuestion (or 'quit'): ").strip()
        if question.lower() == "quit":
            break
        if question:
            print("\n" + answer(question))