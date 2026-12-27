import json
import html
import unicodedata
from pathlib import Path

from extract_graph import extract_graph

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunks.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "graph_extractions.json"
)


# Allowed relationship mappings
RELATIONSHIP_TARGETS = {
    "SUPPORTS": "Crop",
    "AVAILABLE_IN": "Location",
    "EXCLUDES_LOCATION": "Location",
    "PROVIDES": "Benefit",
    "HAS_ELIGIBILITY": "Eligibility",
    "CONTACT": "Authority",
    "TARGETS": "Beneficiary",
    "SUPPORTS_EQUIPMENT": "Equipment"
}


def normalize_text(text):

    text = html.unescape(text)

    text = unicodedata.normalize(
        "NFKC", text
    )

    text = text.replace("**", "")

    return " ".join(text.split()).casefold()


def evidence_exists(evidence, content):

    normalized_evidence = normalize_text(evidence)

    normalized_content = normalize_text(content)

    return (
        bool(normalized_evidence)
        and normalized_evidence in normalized_content
    )


def validate_graph(graph, content):

    valid_entities = []
    valid_relationships = []
    warnings = []

    entity_lookup = {}

    # Detect ambiguous local identifiers
    local_ids = [
        entity.local_id
        for entity in graph.entities
    ]

    if len(local_ids) != len(set(local_ids)):

        raise ValueError(
            "Duplicate local entity IDs."
        )

    # Validate entities
    for entity in graph.entities:

        if not entity.name.strip():

            warnings.append(
                f"Empty entity: {entity.local_id}"
            )

            continue

        if not evidence_exists(
            entity.evidence, content
        ):

            warnings.append(
                f"Unsupported entity evidence: "
                f"{entity.name}"
            )

            continue

        valid_entities.append(
            entity.model_dump()
        )

        entity_lookup[entity.local_id] = entity

    # Validate relationships
    for relationship in graph.relationships:

        source = entity_lookup.get(
            relationship.source_id
        )

        target = entity_lookup.get(
            relationship.target_id
        )

        if source is None or target is None:

            warnings.append(
                f"Invalid entity reference: "
                f"{relationship.source_id} -> "
                f"{relationship.target_id}"
            )

            continue

        expected_target = RELATIONSHIP_TARGETS.get(
            relationship.relationship_type
        )

        if (
            source.entity_type != "Scheme"
            or target.entity_type != expected_target
        ):

            warnings.append(
                f"Invalid relationship mapping: "
                f"{relationship.relationship_type}"
            )

            continue

        if not evidence_exists(
            relationship.evidence,
            content
        ):

            warnings.append(
                f"Unsupported relationship evidence: "
                f"{relationship.relationship_type}"
            )

            continue

        valid_relationships.append(
            relationship.model_dump()
        )

    return (
        valid_entities,
        valid_relationships,
        warnings
    )


def save_results(results):

    temp_file = OUTPUT_FILE.with_suffix(".tmp")

    temp_file.write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temp_file.replace(OUTPUT_FILE)


def process_all_chunks():

    chunks = json.loads(
        CHUNKS_FILE.read_text(
            encoding="utf-8"
        )
    )

    current_ids = {
        chunk["chunk_id"]
        for chunk in chunks
    }

    results = []

    # Resume previous extraction if available
    if OUTPUT_FILE.exists():

        previous_results = json.loads(
            OUTPUT_FILE.read_text(
                encoding="utf-8"
            )
        )

        results = [
            result for result in previous_results

            if result["chunk_id"] in current_ids
        ]

    completed_ids = {
        result["chunk_id"]
        for result in results
    }

    print(f"Total chunks: {len(chunks)}")
    print(f"Already processed: {len(completed_ids)}")

    for index, chunk in enumerate(
        chunks,
        start=1
    ):

        chunk_id = chunk["chunk_id"]

        if chunk_id in completed_ids:

            print(
                f"[{index}/{len(chunks)}] "
                f"Skipping completed chunk."
            )

            continue

        print("\n" + "=" * 60)

        print(
            f"Processing chunk "
            f"{index}/{len(chunks)}"
        )

        print(f"Chunk ID: {chunk_id}")

        print(
            f"Section: "
            f"{chunk['metadata'].get('section')}"
        )

        # Extract graph using LLM
        graph = extract_graph(chunk)

        # Validate extracted information
        entities, relationships, warnings = (
            validate_graph(
                graph,
                chunk["page_content"]
            )
        )

        # Store extraction result
        result = {

            "chunk_id": chunk_id,

            "metadata": chunk["metadata"],

            "entities": entities,

            "relationships": relationships,

            "warnings": warnings
        }

        results.append(result)

        completed_ids.add(chunk_id)

        # Save after every successful extraction
        save_results(results)

        print(f"Valid entities: {len(entities)}")

        print(
            f"Valid relationships: "
            f"{len(relationships)}"
        )

        print(f"Warnings: {len(warnings)}")

        for warning in warnings:

            print("Warning:", warning)

    # Save final checkpoint
    save_results(results)

    # Final summary
    print("\n" + "=" * 60)

    print("GRAPH EXTRACTION SUMMARY")

    print("=" * 60)

    print(f"Processed chunks: {len(results)}")

    print(
        "Total extracted entities:",
        sum(
            len(result["entities"])
            for result in results
        )
    )

    print(
        "Total extracted relationships:",
        sum(
            len(result["relationships"])
            for result in results
        )
    )

    print(
        "Total warnings:",
        sum(
            len(result["warnings"])
            for result in results
        )
    )

    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":

    process_all_chunks()