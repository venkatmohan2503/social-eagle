
import argparse
import hashlib
import json
import re
from pathlib import Path

from src.graph.neo4j_connection import (
    get_neo4j_driver,
    NEO4J_DATABASE,
)


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

CHUNKS_FILE = BASE_DIR / "data" / "processed" / "chunks.json"

GRAPH_FILE = (
    BASE_DIR / "data" / "processed" / "graph_extractions.json"
)

ENTITY_TYPES = {
    "Scheme",
    "Crop",
    "Location",
    "Benefit",
    "Eligibility",
    "Authority",
    "Beneficiary",
    "Equipment",
}

RELATIONSHIP_TARGETS = {
    "SUPPORTS": "Crop",
    "AVAILABLE_IN": "Location",
    "EXCLUDES_LOCATION": "Location",
    "PROVIDES": "Benefit",
    "HAS_ELIGIBILITY": "Eligibility",
    "CONTACT": "Authority",
    "TARGETS": "Beneficiary",
    "SUPPORTS_EQUIPMENT": "Equipment",
}


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize(text):
    return " ".join(text.casefold().split())


def generate_id(*values):
    text = json.dumps(values, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --------------------------------------------------
# Ingest existing data into Neo4j
# --------------------------------------------------

def ingest_graph():

    chunks = load_json(CHUNKS_FILE)
    extractions = load_json(GRAPH_FILE)

    chunk_lookup = {
        chunk["chunk_id"]: chunk
        for chunk in chunks
    }

    if (
        len(chunk_lookup) != len(chunks)
        or len(extractions) != len(chunks)
        or set(chunk_lookup) != {
            item["chunk_id"] for item in extractions
        }
    ):
        raise ValueError(
            "Chunk data and graph extractions do not match."
        )

    entities = {}
    relationships = {}
    mentions = set()

    for extraction in extractions:

        chunk_id = extraction["chunk_id"]
        metadata = chunk_lookup[chunk_id]["metadata"]

        local_entities = {
            entity["local_id"]: entity
            for entity in extraction["entities"]
        }

        scheme_scope = "|".join([
            metadata["scheme_level"],
            metadata.get("target_geography", ""),
        ])

        def register_entity(entity, scheme_id=None):

            entity_type = entity["entity_type"]
            name = entity["name"]
            description = entity.get("description", "")

            if entity_type not in ENTITY_TYPES:
                raise ValueError(
                    f"Unknown entity type: {entity_type}"
                )

            scope = ""

            # Keep state and central schemes separate.
            if entity_type == "Scheme":
                scope = scheme_scope

            # Avoid merging unrelated scheme benefits
            # and eligibility conditions.
            elif entity_type in {
                "Benefit", "Eligibility", "Authority"
            }:
                scope = scheme_id or chunk_id
                scope += "|" + normalize(description or "")

            entity_id = generate_id(
                entity_type,
                normalize(name),
                scope,
            )

            if entity_id not in entities:
                entities[entity_id] = {
                    "entity_id": entity_id,
                    "entity_type": entity_type,
                    "name": name,
                    "canonical_name": normalize(name),
                    "description": description or "",
                    "scheme_level": (
                        metadata["scheme_level"]
                        if entity_type == "Scheme"
                        else ""
                    ),
                }

            mentions.add((chunk_id, entity_id))

            return entity_id

        linked_entities = set()

        for relationship in extraction["relationships"]:

            source_local_id = relationship["source_id"]
            target_local_id = relationship["target_id"]

            source = local_entities[source_local_id]
            target = local_entities[target_local_id]

            relationship_type = relationship["relationship_type"]

            if (
                source["entity_type"] != "Scheme"
                or RELATIONSHIP_TARGETS.get(relationship_type)
                != target["entity_type"]
            ):
                raise ValueError(
                    f"Invalid relationship: {relationship_type}"
                )

            source_id = register_entity(source)

            target_id = register_entity(
                target,
                scheme_id=source_id,
            )

            linked_entities.update([
                source_local_id,
                target_local_id,
            ])

            key = (
                source_id,
                relationship_type,
                target_id,
                chunk_id,
            )

            if key not in relationships:
                relationships[key] = {
                    "source_id": source_id,
                    "target_id": target_id,
                    "relationship_type": relationship_type,
                    "chunk_id": chunk_id,
                    "evidence_quotes": [],
                }

            evidence = relationship.get("evidence", "")

            if evidence and (
                evidence not in relationships[key]["evidence_quotes"]
            ):
                relationships[key]["evidence_quotes"].append(
                    evidence
                )

        # Store standalone entities as well.
        for local_id, entity in local_entities.items():
            if local_id not in linked_entities:
                register_entity(entity)

    with get_neo4j_driver() as driver:

        def run(query, rows):
            if rows:
                driver.execute_query(
                    query,
                    rows=rows,
                    database_=NEO4J_DATABASE,
                )

        # 1. Create document and chunk nodes.
        run(
            """
            UNWIND $rows AS row

            MERGE (d:Document {
                document_id: row.metadata.document_id
            })

            SET d.filename = row.metadata.filename,
                d.source = row.metadata.source

            MERGE (c:Chunk {
                chunk_id: row.chunk_id
            })

            SET c += row.metadata
            SET c.content = row.page_content

            MERGE (d)-[:HAS_CHUNK]->(c)
            """,
            chunks,
        )

        # 2. Create entity nodes.
        for label in sorted(ENTITY_TYPES):

            rows = [
                entity for entity in entities.values()
                if entity["entity_type"] == label
            ]

            run(
                f"""
                UNWIND $rows AS row

                MERGE (e:Entity {{
                    entity_id: row.entity_id
                }})

                SET e:{label}
                SET e += row
                """,
                rows,
            )

        # 3. Connect chunks to entities.
        run(
            """
            UNWIND $rows AS row

            MATCH (c:Chunk {chunk_id: row.chunk_id})
            MATCH (e:Entity {entity_id: row.entity_id})

            MERGE (c)-[:MENTIONS]->(e)
            """,
            [
                {
                    "chunk_id": chunk_id,
                    "entity_id": entity_id,
                }
                for chunk_id, entity_id in mentions
            ],
        )

        # 4. Create knowledge graph relationships.
        for relationship_type in RELATIONSHIP_TARGETS:

            rows = [
                relationship
                for relationship in relationships.values()
                if relationship["relationship_type"]
                == relationship_type
            ]

            run(
                f"""
                UNWIND $rows AS row

                MATCH (s:Entity {{
                    entity_id: row.source_id
                }})

                MATCH (t:Entity {{
                    entity_id: row.target_id
                }})

                MERGE (s)-[r:{relationship_type} {{
                    chunk_id: row.chunk_id
                }}]->(t)

                SET r.evidence_chunk_ids = [row.chunk_id],
                    r.evidence_quotes = row.evidence_quotes
                """,
                rows,
            )

    print("\nGRAPH INGESTION COMPLETED")
    print("=" * 50)
    print(f"Chunks: {len(chunks)}")
    print(f"Unique entities: {len(entities)}")
    print(f"Relationships prepared: {len(relationships)}")
    print(f"Chunk-entity connections: {len(mentions)}")


# --------------------------------------------------
# Extract search keywords from user question
# --------------------------------------------------

def extract_keywords(question):

    stopwords = {
        "what", "which", "where", "when", "how",
        "the", "are", "for", "and", "can", "with",
        "does", "about", "available", "scheme",
        "schemes", "give", "tell", "please",
    }

    aliases = {
        "subsidies": "subsidy",
        "farmers": "farmer",
        "seeds": "seed",
        "benefits": "benefit",
    }

    words = re.findall(r"[a-z0-9]+", question.lower())

    return list(dict.fromkeys(
        aliases.get(word, word)
        for word in words
        if len(word) >= 3 and word not in stopwords
    ))


# --------------------------------------------------
# Graph retrieval
# --------------------------------------------------

def retrieve_graph(question, top_k=5, scheme_level=None):

    keywords = extract_keywords(question)

    if not keywords:
        return []

    query = """
    MATCH (s:Scheme)-[r]->(t:Entity)

    WHERE r.chunk_id IS NOT NULL
      AND (
          $scheme_level IS NULL
          OR s.scheme_level = $scheme_level
      )

    WITH s,
         max(size([
             word IN $keywords
             WHERE s.canonical_name CONTAINS word
                OR t.canonical_name CONTAINS word
         ])) AS seed_score

    WHERE seed_score > 0

    MATCH (s)-[r]->(t:Entity)

    WHERE r.chunk_id IS NOT NULL

    MATCH (c:Chunk {chunk_id: r.chunk_id})

    WITH c, s, r, t,
         seed_score + size([
             word IN $keywords
             WHERE s.canonical_name CONTAINS word
                OR t.canonical_name CONTAINS word
         ]) AS edge_score

    WITH c,
         max(edge_score) AS score,
         collect(DISTINCT {
             source: s.name,
             relationship: type(r),
             target: t.name,
             source_id: s.entity_id,
             target_id: t.entity_id,
             evidence: r.evidence_quotes
         }) AS facts

    RETURN c.chunk_id AS chunk_id,
           c.content AS content,
           properties(c) AS metadata,
           score,
           facts

    ORDER BY score DESC, chunk_id
    LIMIT $top_k
    """

    with get_neo4j_driver() as driver:

        records, _, _ = driver.execute_query(
            query,
            keywords=keywords,
            top_k=top_k,
            scheme_level=scheme_level,
            database_=NEO4J_DATABASE,
        )

    results = []

    for rank, record in enumerate(records, start=1):

        metadata = dict(record["metadata"])
        metadata.pop("content", None)

        results.append({
            "rank": rank,
            "chunk_id": record["chunk_id"],
            "retrieval_method": "graph",
            "graph_score": record["score"],
            "content": record["content"],
            "metadata": metadata,
            "graph_facts": record["facts"],
        })

    return results


# --------------------------------------------------
# Test graph ingestion or retrieval
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--ingest", action="store_true")
    args = parser.parse_args()

    if args.ingest:
        ingest_graph()

    else:
        question = input("\nEnter your question: ")

        results = retrieve_graph(question)

        print(f"\nRetrieved chunks: {len(results)}")

        for result in results:

            print("\n" + "=" * 60)
            print("Rank:", result["rank"])
            print("Chunk ID:", result["chunk_id"])
            print("Graph score:", result["graph_score"])

            print("\nGRAPH RELATIONSHIPS")

            for fact in result["graph_facts"]:
                print(
                    f"{fact['source']} "
                    f"--[{fact['relationship']}]--> "
                    f"{fact['target']}"
                )

            print("\nRETRIEVED CONTENT")
            print(result["content"])
