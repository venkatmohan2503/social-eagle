from vector_store import get_vector_store


def retrieve_documents(
    question,
    top_k=5,
    scheme_level=None
):

    if not question.strip():

        raise ValueError(
            "Question cannot be empty."
        )

    if top_k < 1:

        raise ValueError(
            "Top-K must be greater than zero."
        )

    # Initialize ChromaDB
    vector_store = get_vector_store()

    if not vector_store.get()["ids"]:

        raise ValueError(
            "Vector database is empty. Run ingestion first."
        )

    # Configure optional metadata filter
    metadata_filter = None

    if scheme_level:

        scheme_level = scheme_level.strip().title()

        if scheme_level not in ["State", "Central"]:

            raise ValueError(
                "Scheme level must be State or Central."
            )

        metadata_filter = {
            "scheme_level": scheme_level
        }

    # Perform vector similarity search
    results = vector_store.similarity_search_with_score(
        query=question,
        k=top_k,
        filter=metadata_filter
    )

    retrieved_documents = []

    for rank, (document, distance) in enumerate(
        results,
        start=1
    ):

        metadata = document.metadata

        distance = float(distance)

        cosine_similarity = 1 - distance

        retrieved_documents.append({

            "rank": rank,

            "chunk_id": metadata["chunk_id"],

            "retrieval_method": "vector",

            "cosine_distance": distance,

            "cosine_similarity": cosine_similarity,

            "content": document.page_content,

            "metadata": metadata

        })

    return retrieved_documents


def display_results(question, results):

    print("\n" + "=" * 60)
    print("VECTOR RETRIEVAL RESULTS")
    print("=" * 60)

    print(f"Question: {question}")
    print(f"Retrieved chunks: {len(results)}")

    for result in results:

        metadata = result["metadata"]

        print("\n" + "-" * 60)

        print(f"Rank: {result['rank']}")

        print(f"Chunk ID: {result['chunk_id']}")

        print(
            f"Cosine Distance: "
            f"{result['cosine_distance']:.4f}"
        )

        print(
            f"Cosine Similarity: "
            f"{result['cosine_similarity']:.4f}"
        )

        print(
            f"Scheme Level: "
            f"{metadata.get('scheme_level')}"
        )

        print(
            f"Section: "
            f"{metadata.get('section')}"
        )

        print(
            f"Content Type: "
            f"{metadata.get('content_type')}"
        )

        print(
            f"Source: "
            f"{metadata.get('source')}"
        )

        print(
            f"Current Validity: "
            f"{metadata.get('current_validity')}"
        )

        print("\nRETRIEVED CONTENT")
        print("-" * 60)

        print(result["content"])


if __name__ == "__main__":

    question = input(
        "Enter your question: "
    )

    results = retrieve_documents(
        question=question,
        top_k=5,
        scheme_level="State"
    ),
    
    results = retrieve_documents(
        question=question,
        top_k=5,
        scheme_level="Central"
    )
    

    display_results(question, results)