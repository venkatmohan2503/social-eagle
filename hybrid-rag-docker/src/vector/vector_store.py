from pathlib import Path

from langchain_chroma import Chroma

from embedding_model import get_embedding_model

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHROMA_DIR = PROJECT_ROOT / "chroma_db"

COLLECTION_NAME = "agri_schemes_v1"


def get_vector_store():

    # Initialize embedding model
    embedding_model = get_embedding_model()

    # Create persistent vector database
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_model,
        persist_directory=str(CHROMA_DIR),
        collection_configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )

    return vector_store


if __name__ == "__main__":

    print("Initializing ChromaDB...")

    vector_store = get_vector_store()

    records = vector_store.get()

    print("\nChromaDB initialized successfully.")

    print(f"Collection: {COLLECTION_NAME}")

    print(f"Storage directory: {CHROMA_DIR}")

    print(f"Stored documents: {len(records['ids'])}")

    print("Distance metric: Cosine")