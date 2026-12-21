from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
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


# 1. Load and split the documents
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
chunks = []
for path in sorted(Path("docs").glob("*.txt")):
    text = path.read_text(encoding="utf-8")
    for i, piece in enumerate(splitter.split_text(text)):
        metadata = {"chunk_id": f"{path.name}-{i}", "source": path.name}
        chunks.append(Document(page_content=piece, metadata=metadata))

# 2. Clear the previous build
graph = Neo4jGraph(refresh_schema=False)
graph.query("MATCH (n) WHERE n:Chunk OR n:Entity DETACH DELETE n")

# 3. Store chunks with their embeddings
Neo4jVector.from_documents(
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