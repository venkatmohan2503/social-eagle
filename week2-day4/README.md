# PDF RAG Chatbot

A simple Retrieval-Augmented Generation (RAG) chatbot with a Streamlit UI. Ask questions about the PDFs in the `data/` folder and get answers grounded in their content.

## How it works

| Step | Tool |
|------|------|
| Load PDFs | LangChain `PyPDFDirectoryLoader` |
| Chunking | `RecursiveCharacterTextSplitter` (800 chars, 100 overlap) |
| Embedding | HuggingFace `sentence-transformers/all-MiniLM-L6-v2` (runs locally) |
| Vector store | ChromaDB (in memory, rebuilt on each app start) |
| Retrieval | Top `K = 6` most similar chunks |
| LLM | OpenAI `gpt-4o-mini` |
| Tracing | LangSmith (token usage, latency, cost, conversation threads) |
| Retrieval evaluation | LLM-as-judge reciprocal rank (for MRR), logged to LangSmith as `reciprocal_rank` metadata |

Greetings and out-of-scope questions get a short, friendly message instead of an answer.

## Project structure

```
week2-day4/
├── rag_app.py     # the whole app
├── data/          # PDFs to chat with
├── .env           # API keys (not committed)
└── README.md
```

## Prerequisites

- Python 3.10+
- An OpenAI API key
- A LangSmith API key (optional, only for tracing)

## Setup

1. Go to the app folder:
   ```bash
   cd social-eagle/week2-day4
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install streamlit python-dotenv pypdf langchain langchain-community \
     langchain-text-splitters langchain-huggingface langchain-chroma \
     langchain-openai chromadb sentence-transformers
   ```

4. Create a `.env` file in this folder:
   ```
   OPENAI_API_KEY="your-openai-key"
   LANGSMITH_API_KEY="your-langsmith-key"
   ```

5. Put your PDF files in the `data/` folder.

## Run

```bash
streamlit run rag_app.py
```

Open http://localhost:8501 in your browser. The first start downloads the embedding model and indexes the PDFs, which takes a short while.

To stop the app, press `Ctrl+C` in the terminal. After changing `rag_app.py` or adding PDFs, stop and restart the app so the PDFs are re-indexed.

## Tracing and evaluation (LangSmith)

- Traces go to the LangSmith project `pdf-rag-chatbot` (change it with the `LANGSMITH_PROJECT` environment variable).
- Each question is one `rag_answer` trace showing input/output tokens, latency and cost. Questions from the same chat session are grouped in the **Threads** tab.
- The retrieval quality of each question is logged in the trace metadata as `reciprocal_rank` (1 divided by the rank of the first relevant chunk, 0 if none). Averaging it across questions gives the MRR. Greetings and out-of-scope questions score 0, so filter them out when averaging.
- To turn tracing off, remove the `LANGSMITH_TRACING` line in `rag_app.py`.

## Configuration

Edit these in `rag_app.py`:

- `K`: number of chunks retrieved per question (higher gives more context but more tokens)
- `chunk_size` / `chunk_overlap`: chunking settings in `build_vector_store`
- `model` in `ChatOpenAI(...)`: the OpenAI model used for answers
- `model_name` in `HuggingFaceEmbeddings(...)`: the embedding model

## Troubleshooting

- **`OPENAI_API_KEY` errors:** check that `.env` is in this folder and the key is valid.
- **No traces in LangSmith:** restart the app, then check the `pdf-rag-chatbot` project (not `default`) and that `LANGSMITH_API_KEY` is set.
- **`incompatible architecture` import errors on Apple Silicon:** the virtual environment was created with x86 packages. Create a fresh `.venv` as shown above.
