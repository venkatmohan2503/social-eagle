"""Simple test: builds the knowledge graph from a web page, then answers questions.

Warning: every run deletes all Chunk and Entity nodes in the database first.
"""
from html.parser import HTMLParser
from urllib.request import urlopen

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_neo4j import Neo4jGraph, Neo4jVector
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

load_dotenv()


# The shape we want the model to return
class Fact(BaseModel):
    subject: str
    relation: str
    object: str


class Facts(BaseModel):
    facts: list[Fact]


class PageTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden_depth += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden_depth:
            self.hidden_depth -= 1

    def handle_data(self, data):
        if not self.hidden_depth and data.strip():
            self.parts.append(data.strip())


# 1. Load and split the documents
url = "https://agritech.tnau.ac.in/agricultural_engineering/agriengg_govt_schemes.html#scheme1"
with urlopen(url, timeout=30) as response:
    html = response.read().decode(response.headers.get_content_charset() or "utf-8")

parser = PageTextParser()
parser.feed(html)
text = "\n".join(parser.parts)
if not text.strip():
    raise ValueError(f"No text found at {url}")

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
chunks = []
for i, piece in enumerate(splitter.split_text(text)):
    metadata = {"chunk_id": f"{url}-{i}", "source": url}
    chunks.append(Document(page_content=piece, metadata=metadata))

# 2. Clear the previous build
graph = Neo4jGraph(refresh_schema=False)
graph.query("MATCH (n) WHERE n:Chunk OR n:Entity DETACH DELETE n")

# 3. Store chunks with their embeddings
store = Neo4jVector.from_documents(
    chunks,
    OpenAIEmbeddings(model="text-embedding-3-small"),
    ids=[c.metadata["chunk_id"] for c in chunks],
    index_name="chunks",
)

# 4. Extract facts from each chunk and add them to the graph
extractor = ChatOpenAI(model="gpt-6-luna").with_structured_output(Facts)

SAVE_FACT = """
MATCH (c:Chunk {chunk_id: $chunk_id})
MERGE (s:Entity {name: $subject})
MERGE (o:Entity {name: $object})
MERGE (s)-[:RELATED {type: $relation}]->(o)
MERGE (c)-[:MENTIONS]->(s)
MERGE (c)-[:MENTIONS]->(o)
"""

for chunk in chunks:
    result = extractor.invoke(
        "Extract the facts in this text as subject, relation, object. "
        "Use full names, the same spelling every time, and relations in "
        "UPPER_SNAKE_CASE. Only use what the text says.\n\n" + chunk.page_content
    )
    for fact in result.facts:
        graph.query(SAVE_FACT, params={**fact.model_dump(), "chunk_id": chunk.metadata["chunk_id"]})
    print(f"{chunk.metadata['chunk_id']}: {len(result.facts)} facts")

# 5. Ask questions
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
chain = prompt | ChatOpenAI(model="gpt-6-luna") | StrOutputParser()


def answer(question):
    docs = store.similarity_search(question, k=3)
    ids = [d.metadata["chunk_id"] for d in docs]
    rows = graph.query(FIND_FACTS, params={"ids": ids})
    text = "\n\n".join(d.page_content for d in docs)
    facts = "\n".join(f"{r['subject']} {r['relation']} {r['object']}" for r in rows)
    print("\n--- Facts used ---\n" + facts)
    return chain.invoke({"text": text, "facts": facts, "question": question})


while True:
    question = input("\nQuestion (or 'quit'): ").strip()
    if question.lower() == "quit":
        break
    if question:
        print("\n" + answer(question))