import json
from pathlib import Path

from langchain_core.documents import Document

from vector_store import get_vector_store

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunks.json"
)


def load_chunks():

    if not CHUNKS_FILE.exists():

        raise FileNotFoundError(
            f"Chunks file not found: {CHUNKS_FILE}"
        )

    records = json.loads(
        CHUNKS_FILE.read_text(encoding="utf-8")
    )

    if not records:
        raise ValueError("No chunks found.")

    documents = []
    chunk_ids = []

    for record in records:

        chunk_id = record["chunk_id"]

        if record["metadata"]["chunk_id"] != chunk_id:
            raise ValueError(
                f"Chunk ID mismatch: {chunk_id}"
            )

        document = Document(
            page_content=record["page_content"],
            metadata=record["metadata"]
        )

        documents.append(document)
        chunk_ids.append(chunk_id)

    if len(chunk_ids) != len(set(chunk_ids)):

        raise ValueError(
            "Duplicate chunk IDs found."
        )

    return documents, chunk_ids


def ingest_vectors():

    # Load prepared chunks
    documents, chunk_ids = load_chunks()

    print(f"Chunks loaded: {len(documents)}")

    # Initialize vector database
    vector_store = get_vector_store()

    # Identify existing records
    existing_ids = set(
        vector_store.get()["ids"]
    )

    print(f"Existing records: {len(existing_ids)}")

    # Detect outdated records
    stale_ids = existing_ids - set(chunk_ids)

    if stale_ids:

        raise ValueError(
            "Existing database contains outdated chunks. "
            "Reconcile them before ingestion."
        )

    new_documents = []
    new_ids = []

    # Avoid re-embedding existing chunks
    for document, chunk_id in zip(
        documents, chunk_ids
    ):

        if chunk_id not in existing_ids:

            new_documents.append(document)
            new_ids.append(chunk_id)

    if new_documents:

        print(
            f"Generating embeddings for "
            f"{len(new_documents)} chunks..."
        )

        vector_store.add_documents(
            documents=new_documents,
            ids=new_ids
        )

    else:

        print("All chunks already exist.")

    # Validate stored records
    stored_ids = set(
        vector_store.get()["ids"]
    )

    if stored_ids != set(chunk_ids):

        raise ValueError(
            "Stored chunk IDs do not match source dataset."
        )

    # Verify one stored embedding
    sample = vector_store.get(
        ids=[chunk_ids[0]],
        include=[
            "embeddings",
            "documents",
            "metadatas"
        ]
    )

    embedding_dimensions = len(
        sample["embeddings"][0]
    )

    print("\nINGESTION SUMMARY")
    print("=" * 60)

    print(f"Source chunks: {len(documents)}")
    print(f"Previously stored: {len(existing_ids)}")
    print(f"New chunks added: {len(new_documents)}")
    print(f"Total stored chunks: {len(stored_ids)}")
    print(f"Embedding dimensions: {embedding_dimensions}")

    print("\nIngestion completed successfully.")


if __name__ == "__main__":

    ingest_vectors()