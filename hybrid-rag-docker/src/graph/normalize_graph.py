import json
import hashlib
import unicodedata

from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed"

INPUT_FILE = DATA_DIR / "graph_extractions.json"

OUTPUT_FILE = DATA_DIR / "normalized_graph.json"

CHUNKS_FILE = DATA_DIR / "chunks.json"

# Entity types that must preserve scheme context
SCOPED_TYPES = {
    "Benefit",
    "Eligibility",
    "Authority"
}


def normalize_name(name):

    name = unicodedata.normalize(
        "NFKC", name
    )

    name = name.replace("**", "")

    return " ".join(
        name.strip(" .,:;").split()
    ).casefold()


def generate_id(
    entity_type,
    canonical_name,
    scope,
    qualifier
):

    identity = json.dumps(
        [
            entity_type,
            canonical_name,
            scope,
            qualifier
        ],
        ensure_ascii=False
    )

    digest = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:24]

    return f"{entity_type.lower()}_{digest}"


def normalize_graph():

    extractions = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    source_chunks = json.loads(
        CHUNKS_FILE.read_text(encoding="utf-8")
    )

    expected_ids = {
        chunk["chunk_id"]
        for chunk in source_chunks
    }

    extraction_ids = {
        item["chunk_id"]
        for item in extractions
    }

    if (
        expected_ids != extraction_ids
        or len(extractions) != len(extraction_ids)
    ):

        raise ValueError(
            "Graph extractions do not match source chunks."
        )

    entities = {}
    relationships = {}
    mentions = {}

    warning_counts = Counter()

    # --------------------------------------------------
    # Register normalized entity
    # --------------------------------------------------

    def register_entity(
        entity,
        extraction,
        scheme_id=None
    ):

        entity_type = entity["entity_type"]

        canonical_name = normalize_name(
            entity["name"]
        )

        metadata = extraction["metadata"]

        chunk_id = extraction["chunk_id"]

        scope = ""
        qualifier = ""

        # Keep state and central scheme identities separate
        if entity_type == "Scheme":

            scope = (
                metadata["scheme_level"]
                + "|"
                + metadata["target_geography"]
            )

        # Keep benefits and conditions scheme-specific
        elif entity_type in SCOPED_TYPES:

            scope = scheme_id or f"unlinked:{chunk_id}"

            qualifier = normalize_name(
                entity["description"]
            )

        entity_id = generate_id(
            entity_type,
            canonical_name,
            scope,
            qualifier
        )

        if entity_id not in entities:

            entities[entity_id] = {

                "entity_id": entity_id,

                "entity_type": entity_type,

                "name": entity["name"],

                "canonical_name": canonical_name,

                "scope": scope,

                "descriptions": [],

                "aliases": [],

                "evidence_chunk_ids": []
            }

            if entity_type == "Scheme":

                entities[entity_id]["scheme_level"] = (
                    metadata["scheme_level"]
                )

                entities[entity_id]["current_validity"] = (
                    metadata.get(
                        "current_validity",
                        "Not verified"
                    )
                )

        # Consolidate evidence and descriptions
        stored = entities[entity_id]

        if entity["description"] not in stored["descriptions"]:

            stored["descriptions"].append(
                entity["description"]
            )

        if entity["name"] not in stored["aliases"]:

            stored["aliases"].append(
                entity["name"]
            )

        if chunk_id not in stored["evidence_chunk_ids"]:

            stored["evidence_chunk_ids"].append(
                chunk_id
            )

        # Track chunk-to-entity references
        mention_key = (chunk_id, entity_id)

        if mention_key not in mentions:

            mentions[mention_key] = {

                "chunk_id": chunk_id,

                "entity_id": entity_id,

                "evidence": []
            }

        if entity["evidence"] not in mentions[
            mention_key
        ]["evidence"]:

            mentions[mention_key]["evidence"].append(
                entity["evidence"]
            )

        return entity_id

    # --------------------------------------------------
    # Process graph extractions
    # --------------------------------------------------

    for extraction in extractions:

        chunk_id = extraction["chunk_id"]

        local_entities = {
            entity["local_id"]: entity
            for entity in extraction["entities"]
        }

        linked_entities = set()

        for warning in extraction.get("warnings", []):

            category = warning.split(":", 1)[0]

            warning_counts[category] += 1

        # Normalize relationships and their entities
        for relationship in extraction["relationships"]:

            source = local_entities[
                relationship["source_id"]
            ]

            target = local_entities[
                relationship["target_id"]
            ]

            source_id = register_entity(
                source,
                extraction
            )

            target_id = register_entity(
                target,
                extraction,
                scheme_id=source_id
            )

            linked_entities.add(source["local_id"])
            linked_entities.add(target["local_id"])

            relationship_type = relationship[
                "relationship_type"
            ]

            relationship_key = (
                source_id,
                relationship_type,
                target_id
            )

            if relationship_key not in relationships:

                relationships[relationship_key] = {

                    "source_id": source_id,

                    "target_id": target_id,

                    "relationship_type": relationship_type,

                    "evidence_chunk_ids": [],

                    "evidence": []
                }

            stored = relationships[relationship_key]

            if chunk_id not in stored["evidence_chunk_ids"]:

                stored["evidence_chunk_ids"].append(
                    chunk_id
                )

            evidence_record = {

                "chunk_id": chunk_id,

                "quote": relationship["evidence"]
            }

            if evidence_record not in stored["evidence"]:

                stored["evidence"].append(
                    evidence_record
                )

        # Preserve valid standalone entities
        for entity in extraction["entities"]:

            if entity["local_id"] not in linked_entities:

                register_entity(
                    entity,
                    extraction
                )

    # --------------------------------------------------
    # Prepare consolidated graph
    # --------------------------------------------------

    normalized_graph = {

        "entities": list(entities.values()),

        "relationships": list(relationships.values()),

        "mentions": list(mentions.values())
    }

    OUTPUT_FILE.write_text(
        json.dumps(
            normalized_graph,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    # --------------------------------------------------
    # Display summary
    # --------------------------------------------------

    print("GRAPH NORMALIZATION SUMMARY")
    print("=" * 60)

    print(f"Source chunks: {len(extractions)}")

    print(
        f"Original entities: "
        f"{sum(len(x['entities']) for x in extractions)}"
    )

    print(f"Normalized entities: {len(entities)}")

    print(
        f"Original relationships: "
        f"{sum(len(x['relationships']) for x in extractions)}"
    )

    print(
        f"Normalized relationships: "
        f"{len(relationships)}"
    )

    print(f"Chunk-entity mentions: {len(mentions)}")

    print("\nENTITY DISTRIBUTION")
    print("-" * 60)

    entity_counts = Counter(
        entity["entity_type"]
        for entity in entities.values()
    )

    for entity_type, count in entity_counts.items():

        print(f"{entity_type}: {count}")

    print("\nRELATIONSHIP DISTRIBUTION")
    print("-" * 60)

    relationship_counts = Counter(
        relationship["relationship_type"]
        for relationship in relationships.values()
    )

    for relationship_type, count in (
        relationship_counts.items()
    ):

        print(f"{relationship_type}: {count}")

    print("\nEXTRACTION WARNING SUMMARY")
    print("-" * 60)

    for category, count in warning_counts.items():

        print(f"{category}: {count}")

    print(f"\nOutput file: {OUTPUT_FILE}")


if __name__ == "__main__":

    normalize_graph()