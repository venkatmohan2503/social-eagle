import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")

NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")

NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

NEO4J_DATABASE = os.getenv(
    "NEO4J_DATABASE",
    "neo4j"
)


def get_neo4j_driver():

    if not all([
        NEO4J_URI,
        NEO4J_USERNAME,
        NEO4J_PASSWORD
    ]):

        raise ValueError(
            "Neo4j credentials are not configured."
        )

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(
            NEO4J_USERNAME,
            NEO4J_PASSWORD
        )
    )

    return driver


def test_connection():

    print("Connecting to Neo4j...")

    with get_neo4j_driver() as driver:

        # Verify database connectivity
        driver.verify_connectivity()

        print("Neo4j connection successful.")
        print(f"Database: {NEO4J_DATABASE}")

        # Count demonstration nodes
        records, summary, keys = driver.execute_query(
            """
            MATCH (n:RagDemo)
            RETURN count(n) AS demo_nodes
            """,
            database_=NEO4J_DATABASE
        )

        print(
            "Demo nodes:",
            records[0]["demo_nodes"]
        )

        # Count demonstration relationships
        records, summary, keys = driver.execute_query(
            """
            MATCH (:RagDemo)-[r]->(:RagDemo)
            RETURN count(r) AS demo_relationships
            """,
            database_=NEO4J_DATABASE
        )

        print(
            "Demo relationships:",
            records[0]["demo_relationships"]
        )

        # Retrieve database constraints
        records, summary, keys = driver.execute_query(
            """
            SHOW CONSTRAINTS
            YIELD name
            RETURN name
            ORDER BY name
            """,
            database_=NEO4J_DATABASE
        )

        print("\nDATABASE CONSTRAINTS")

        for record in records:

            print(record["name"])


if __name__ == "__main__":

    test_connection()