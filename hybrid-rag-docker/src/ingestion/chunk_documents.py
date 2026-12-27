
import re
import hashlib
import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from load_documents import load_documents


# =========================================================
# CONFIGURATION
# =========================================================

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunks.json"
)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", " ", ""]
)


# =========================================================
# TABLE-AWARE CHUNKING
# =========================================================

def split_table(table_lines, section):

    # Preserve Markdown table header
    header = table_lines[:2]
    rows = table_lines[2:]

    chunks = []
    buffer = []
    column_header = None
    current_section = section

    def render():

        repeated_header = []

        if column_header and column_header not in buffer:
            repeated_header = [column_header]

        return (
            f"Section: {current_section}\n\n"
            + "\n".join(
                header + repeated_header + buffer
            )
        )

    def flush():

        if buffer:

            chunks.append(
                (render(), current_section)
            )

            buffer.clear()

    # Preserve a short or incomplete table block
    if not rows:

        content = "\n".join(table_lines).strip()

        if content:
            return [
                (
                    f"Section: {section}\n\n{content}",
                    section
                )
            ]

        return []

    for row in rows:

        # Extract individual table cells
        cells = [
            cell.strip()
            for cell in re.split(
                r"(?<!\\)\|", row
            )[1:-1]
        ]

        populated = [
            cell for cell in cells if cell
        ]

        # Detect numbered scheme headings
        if len(populated) == 1:

            heading = populated[0].replace(
                "**", ""
            ).strip()

            if (
                populated[0].startswith("**")
                and re.match(r"^\d+\.", heading)
            ):

                flush()
                current_section = heading

        # Detect table column headings
        if (
            len(populated) >= 2
            and all(
                cell.startswith("**")
                for cell in populated
            )
        ):

            flush()
            column_header = row

        # Estimate chunk length
        candidate = render() + "\n" + row

        # Preserve complete rows and continuation rows
        if (
            buffer
            and len(candidate) > CHUNK_SIZE
            and cells
            and cells[0]
        ):

            flush()

        buffer.append(row)

    flush()

    return chunks


# =========================================================
# PROCESS INDIVIDUAL DOCUMENT
# =========================================================

def chunk_document(document):

    lines = document.page_content.splitlines()

    text_buffer = []
    table_buffer = []
    chunks = []

    default_section = document.metadata.get(
        "title",
        "Unknown"
    )

    current_section = default_section

    # -----------------------------------------------------
    # Create individual LangChain chunk
    # -----------------------------------------------------

    def add_chunk(content, content_type, section):

        metadata = document.metadata.copy()

        metadata["content_type"] = content_type
        metadata["section"] = section

        chunks.append(
            Document(
                page_content=content,
                metadata=metadata
            )
        )

    # -----------------------------------------------------
    # Process normal text
    # -----------------------------------------------------

    def flush_text():

        if not text_buffer:
            return

        content = "\n".join(text_buffer).strip()

        if content:

            text_chunks = text_splitter.split_text(
                content
            )

            for text in text_chunks:

                add_chunk(
                    f"Section: {current_section}\n\n{text}",
                    "text",
                    current_section
                )

        text_buffer.clear()

    # -----------------------------------------------------
    # Process Markdown tables
    # -----------------------------------------------------

    def flush_table():

        if not table_buffer:
            return

        table_chunks = split_table(
            table_buffer,
            current_section
        )

        for content, section in table_chunks:

            add_chunk(
                content,
                "table",
                section
            )

        table_buffer.clear()

    # -----------------------------------------------------
    # Identify text blocks and table blocks
    # -----------------------------------------------------

    for line in lines:

        line = line.strip()

        # Identify Markdown table rows
        if line.startswith("|") and line.endswith("|"):

            flush_text()
            table_buffer.append(line)

            continue

        # End of table
        flush_table()

        # Identify horizontal separator
        if line == "---":

            flush_text()
            current_section = default_section

            continue

        # Identify document or scheme headings
        heading = line.replace("**", "").strip()

        if line.startswith("# "):

            flush_text()

            current_section = line[2:].strip()

        elif (
            line.startswith("**")
            and re.match(r"^\d+\.", heading)
        ):

            flush_text()

            current_section = heading

        text_buffer.append(line)

    # Process remaining buffers
    flush_text()
    flush_table()

    return chunks


# =========================================================
# GENERATE DOCUMENT IDS AND CHUNK IDS
# =========================================================

def assign_chunk_ids(chunks):

    document_counters = {}
    content_counters = {}

    for chunk in chunks:

        metadata = chunk.metadata

        source = metadata["source"]

        section = metadata.get(
            "section",
            ""
        )

        scheme_level = metadata[
            "scheme_level"
        ].lower()

        # Generate stable document ID
        document_id = hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()[:16]

        # Generate document-level chunk index
        document_counters[document_id] = (
            document_counters.get(document_id, 0) + 1
        )

        # Track identical content
        content_key = (
            source,
            section,
            chunk.page_content
        )

        content_counters[content_key] = (
            content_counters.get(content_key, 0) + 1
        )

        # Generate deterministic hash input
        hash_input = json.dumps(
            [
                source,
                section,
                chunk.page_content,
                content_counters[content_key]
            ],
            ensure_ascii=False
        )

        # Generate chunk ID
        digest = hashlib.sha256(
            hash_input.encode("utf-8")
        ).hexdigest()[:24]

        chunk_id = f"{scheme_level}_{digest}"

        # Assign metadata
        metadata["document_id"] = document_id

        metadata["chunk_id"] = chunk_id

        metadata["chunk_index"] = (
            document_counters[document_id]
        )

    return chunks


# =========================================================
# PROCESS ALL DOCUMENTS
# =========================================================

def chunk_documents(documents):

    all_chunks = []

    for document in documents:

        chunks = chunk_document(document)

        print(
            f"{document.metadata['filename']}: "
            f"{len(chunks)} chunks"
        )

        all_chunks.extend(chunks)

    # Generate identifiers
    all_chunks = assign_chunk_ids(all_chunks)

    return all_chunks


# =========================================================
# VALIDATE CHUNKS
# =========================================================

def validate_chunks(chunks):

    required_fields = [
        "chunk_id",
        "document_id",
        "chunk_index",
        "source",
        "filename",
        "scheme_level",
        "target_geography",
        "section",
        "content_type"
    ]

    if not chunks:

        raise ValueError("No chunks generated.")

    chunk_ids = set()

    oversized_chunks = 0

    for chunk in chunks:

        # Validate non-empty content
        if not chunk.page_content.strip():

            raise ValueError(
                "Empty chunk detected."
            )

        # Validate required metadata
        for field in required_fields:

            if field not in chunk.metadata:

                raise ValueError(
                    f"Missing metadata field: {field}"
                )

            if not chunk.metadata[field]:

                raise ValueError(
                    f"Empty metadata field: {field}"
                )

        chunk_id = chunk.metadata["chunk_id"]

        # Validate unique chunk ID
        if chunk_id in chunk_ids:

            raise ValueError(
                f"Duplicate chunk ID: {chunk_id}"
            )

        chunk_ids.add(chunk_id)

        # Identify oversized chunks
        if len(chunk.page_content) > CHUNK_SIZE:

            oversized_chunks += 1

        # Validate content type
        if chunk.metadata["content_type"] not in [
            "text",
            "table"
        ]:

            raise ValueError(
                "Invalid content type."
            )

    print("\nCHUNK VALIDATION")
    print("-" * 60)

    print(f"Valid chunks: {len(chunks)}")

    print(f"Unique chunk IDs: {len(chunk_ids)}")

    print(
        f"Chunks above target size: "
        f"{oversized_chunks}"
    )

    print("Validation completed successfully.")


# =========================================================
# EXPORT CHUNKS TO JSON
# =========================================================

def export_chunks(chunks):

    records = []

    for chunk in chunks:

        records.append({
            "chunk_id": chunk.metadata["chunk_id"],
            "page_content": chunk.page_content,
            "metadata": chunk.metadata
        })

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        json.dumps(
            records,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    # Verify exported JSON
    saved_records = json.loads(
        OUTPUT_FILE.read_text(encoding="utf-8")
    )

    if len(saved_records) != len(records):

        raise ValueError(
            "JSON export record count mismatch."
        )

    print("\nJSON EXPORT")
    print("-" * 60)

    print(f"Exported chunks: {len(records)}")

    print(f"File: {OUTPUT_FILE}")

    print(
        f"File size: "
        f"{OUTPUT_FILE.stat().st_size} bytes"
    )


# =========================================================
# DISPLAY CHUNK STATISTICS
# =========================================================

def display_statistics(documents, chunks):

    text_count = sum(
        chunk.metadata["content_type"] == "text"
        for chunk in chunks
    )

    table_count = sum(
        chunk.metadata["content_type"] == "table"
        for chunk in chunks
    )

    state_count = sum(
        chunk.metadata["scheme_level"].lower() == "state"
        for chunk in chunks
    )

    central_count = sum(
        chunk.metadata["scheme_level"].lower() == "central"
        for chunk in chunks
    )

    lengths = [
        len(chunk.page_content)
        for chunk in chunks
    ]

    average_size = sum(lengths) / len(lengths)

    print("\nCHUNK STATISTICS")
    print("=" * 60)

    print(f"Total documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")

    print(f"\nState chunks: {state_count}")
    print(f"Central chunks: {central_count}")

    print(f"\nText chunks: {text_count}")
    print(f"Table chunks: {table_count}")

    print(f"\nMinimum chunk size: {min(lengths)}")

    print(f"Maximum chunk size: {max(lengths)}")

    print(
        f"Average chunk size: "
        f"{average_size:.2f}"
    )

    print(f"Target chunk size: {CHUNK_SIZE}")

    print(f"Text chunk overlap: {CHUNK_OVERLAP}")


# =========================================================
# DISPLAY CHUNK PREVIEWS
# =========================================================

def display_chunk_previews(chunks, preview_count=5):

    print("\nCHUNK PREVIEWS")

    for index, chunk in enumerate(
        chunks[:preview_count],
        start=1
    ):

        print("\n" + "=" * 60)

        print(f"CHUNK {index}")

        print("=" * 60)

        print(
            "Chunk ID:",
            chunk.metadata["chunk_id"]
        )

        print(
            "Document ID:",
            chunk.metadata["document_id"]
        )

        print(
            "Chunk Index:",
            chunk.metadata["chunk_index"]
        )

        print(
            "Scheme Level:",
            chunk.metadata["scheme_level"]
        )

        print(
            "Content Type:",
            chunk.metadata["content_type"]
        )

        print(
            "Section:",
            chunk.metadata["section"]
        )

        print(
            "Source:",
            chunk.metadata["source"]
        )

        print(
            "Content Length:",
            len(chunk.page_content)
        )

        print("\nCONTENT")
        print("-" * 60)

        print(chunk.page_content)


# =========================================================
# MAIN EXECUTION
# =========================================================

if __name__ == "__main__":

    print("=" * 60)
    print("HYBRID RAG - DOCUMENT CHUNKING")
    print("=" * 60)

    # Step 1: Load documents
    documents = load_documents()

    # Step 2: Generate chunks and identifiers
    chunks = chunk_documents(documents)

    # Step 3: Validate chunks
    validate_chunks(chunks)

    # Step 4: Export JSON
    export_chunks(chunks)

    # Step 5: Display statistics
    display_statistics(documents, chunks)

    # Step 6: Preview generated chunks
    display_chunk_previews(
        chunks,
        preview_count=5
    )

    print("\n" + "=" * 60)
    print("DOCUMENT PROCESSING COMPLETED")
    print("=" * 60)
