from pathlib import Path
from langchain_core.documents import Document

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"


def extract_metadata(content):

    # Separate metadata header from actual content
    header, separator, body = content.partition("\n---\n")

    if not separator:
        raise ValueError("Metadata separator not found.")

    metadata = {}

    for line in header.splitlines():

        line = line.strip()

        # Extract document title
        if line.startswith("# "):

            metadata["title"] = line[2:].strip()

        # Extract metadata key and value
        elif line.startswith("- ") and ":" in line:

            key, value = line[2:].split(":", 1)

            key = (
                key.strip()
                .lower()
                .replace(" ", "_")
            )

            metadata[key] = value.strip()

    # Validate required metadata
    required_fields = [
        "title",
        "scheme_level",
        "target_geography",
        "domain",
        "source",
        "extracted_at",
        "current_validity"
    ]

    for field in required_fields:

        if not metadata.get(field):
            raise ValueError(
                f"Missing metadata: {field}"
            )

    return metadata, body.strip()


def load_documents():

    documents = []

    filenames = [
        "state_schemes.md",
        "central_schemes.md"
    ]

    for filename in filenames:

        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        content = file_path.read_text(
            encoding="utf-8"
        )

        # Extract structured metadata
        metadata, body = extract_metadata(content)

        if not body:
            raise ValueError(
                f"Empty content: {filename}"
            )

        # Add file-related metadata
        metadata["filename"] = file_path.name

        metadata["source_file"] = str(
            file_path.relative_to(PROJECT_ROOT)
        )

        # Preserve title in searchable content
        page_content = (
            f"# {metadata['title']}\n\n"
            f"{body}"
        )

        # Create LangChain Document
        document = Document(
            page_content=page_content,
            metadata=metadata
        )

        documents.append(document)

    return documents


if __name__ == "__main__":

    documents = load_documents()

    print(f"Total documents loaded: {len(documents)}")

    for index, document in enumerate(documents, start=1):

        print(f"\nDocument {index}")
        print("=" * 60)

        print("\nMETADATA")

        for key, value in document.metadata.items():
            print(f"{key}: {value}")

        print("\nCONTENT LENGTH")
        print(len(document.page_content))

        print("\nCONTENT PREVIEW")
        print(document.page_content[:300])