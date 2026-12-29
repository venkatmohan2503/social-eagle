# Agriculture Scheme Assistant

A Streamlit chat app that answers questions about Tamil Nadu State and Central
Government agricultural schemes. It retrieves relevant document chunks from a
local ChromaDB vector store and scheme relationships from Neo4j, combines both
sets of evidence, and asks an OpenAI chat model to generate a cited answer.

The app can also show the retrieved sources and, optionally, details from each
retrieval method. Scheme information is based on the collected documents; the
app does not verify whether schemes are currently active or whether a person
meets their eligibility requirements.

## Requirements

- Python 3 and pip
- Docker with the Docker Compose plugin
- An OpenAI API key for embeddings and answer generation

## Setup and run

Run these commands from this directory (`hybrid-rag-docker`).

1. Create a `.env` file in the project directory:

   ```dotenv
   OPENAI_API_KEY=your-openai-api-key

   # Must match the password used by the Neo4j container.
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USERNAME=neo4j
   NEO4J_PASSWORD=replace-with-a-strong-password
   NEO4J_DATABASE=neo4j

   # Optional; these are the application defaults.
   OPENAI_CHAT_MODEL=gpt-5.4-mini
   OPENAI_EMBEDDING_MODEL=text-embedding-3-small
   ```

   Keep `.env` private; it is excluded from Git.

2. Start Neo4j:

   ```bash
   docker compose up -d neo4j
   ```

   Neo4j Browser is available at [http://localhost:7474](http://localhost:7474).
   The Bolt connection is `bolt://localhost:7687`. Sign in with the username
   and password configured above.

3. Create a Python environment and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Build the indexes from the included processed data. These commands are
   required when setting up a new checkout or empty local databases:

   ```bash
   python src/vector/ingest_vectors.py
   python -m src.graph.graph_rag --ingest
   ```

   Vector ingestion creates embeddings through the OpenAI API and stores them
   in `chroma_db/`. Graph ingestion loads `data/processed/chunks.json` and
   `data/processed/graph_extractions.json` into Neo4j.

5. Start the app:

   ```bash
   streamlit run app.py
   ```

   Open the local URL printed by Streamlit (usually
   [http://localhost:8501](http://localhost:8501)).

## Using the app

Enter a question about an agricultural scheme in the chat box. The answer
includes source citations such as `[S1]`; expand **Retrieved Sources** to see
the matching sections and source URLs.

The sidebar lets you:

- Set how many chunks to retrieve from each method (1–10).
- Enable **Show retrieval details** to inspect vector results, graph
  relationships, and the combined context sent to the model.
- Clear the current conversation.

## Data and index refresh

The processed Markdown documents are in `data/processed/`; chunks are saved in
`data/processed/chunks.json`. If you update those source documents, regenerate
the chunks and graph extractions before rebuilding the indexes:

```bash
python src/ingestion/chunk_documents.py
python src/graph/extract_all_graphs.py
python src/vector/ingest_vectors.py
python -m src.graph.graph_rag --ingest
```

Graph extraction calls the configured OpenAI chat model and may incur API
charges. Vector ingestion adds missing chunk IDs; if the source chunk IDs
change, reconcile the existing local ChromaDB data before ingesting, as the
ingestion script intentionally stops when it finds stale records.

## Stopping services

Stop the Neo4j container while retaining its data:

```bash
docker compose down
```

To also remove the Neo4j database volumes and their data:

```bash
docker compose down -v
```

The ChromaDB index is stored locally in `chroma_db/`.
