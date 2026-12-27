import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")


def get_embedding_model():

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not configured."
        )

    model_name = os.getenv(
        "OPENAI_EMBEDDING_MODEL",
        "text-embedding-3-small"
    )

    embeddings = OpenAIEmbeddings(
        model=model_name
    )

    return embeddings


if __name__ == "__main__":

    print("Testing embedding model...")

    embedding_model = get_embedding_model()

    sample_text = (
        "Agricultural seed subsidies "
        "for farmers in Tamil Nadu."
    )

    vector = embedding_model.embed_query(
        sample_text
    )

    print("\nEmbedding generated successfully.")
    print("Input:", sample_text)
    print("Dimensions:", len(vector))
    print("First 10 values:", vector[:10])