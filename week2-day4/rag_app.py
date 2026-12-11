# ---------- 1. Library imports ----------
import os
import uuid
import streamlit as st
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFDirectoryLoader   # reads all PDFs in a folder
from langchain_text_splitters import RecursiveCharacterTextSplitter     # chunking
from langchain_huggingface import HuggingFaceEmbeddings                 # embeddings
from langchain_chroma import Chroma                                     # vector store
from langchain_openai import ChatOpenAI                                 # LLM
from langsmith.run_helpers import get_current_run_tree
from langsmith import traceable                                         # groups the steps into one trace

# Load OPENAI_API_KEY from the .env file
load_dotenv()

# LangSmith tracing: logs each question's retrieval + LLM call, with token usage, latency and cost
os.environ["LANGSMITH_TRACING"] = "true"
os.environ.setdefault("LANGSMITH_PROJECT", "pdf-rag-chatbot")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
K = 6  # number of chunks retrieved per question


# Build the vector store once and cache it so Streamlit doesn't rebuild it on every question
@st.cache_resource
def build_vector_store():
    # ---------- 2. Chunking ----------
    # Load the PDFs, then split the text into small overlapping pieces
    docs = PyPDFDirectoryLoader(DATA_DIR).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(docs)

    # ---------- 3. Embedding ----------
    # Free local HuggingFace model that turns text into vectors
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

    # ---------- 4. Vector store ----------
    # Store chunk vectors in ChromaDB (in memory, rebuilt on each app start, so no duplicates)
    return Chroma.from_documents(chunks, embeddings)


# ---------- 5. LLM ----------
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def judge_retrieval(question, results):
    # LLM-as-judge: ask which retrieved chunks are relevant, then compute the reciprocal rank
    # Reciprocal rank = 1 / rank of the first relevant chunk (0 if none); averaged over questions = MRR
    numbered = "\n\n".join(f"[{i}] {doc.page_content}" for i, doc in enumerate(results, start=1))
    verdict = llm.invoke(
        "Which of the numbered chunks contain information that helps answer the question? "
        "Reply with only the chunk numbers separated by commas, or NONE.\n\n"
        f"Question: {question}\n\nChunks:\n{numbered}"
    ).content
    relevant = [int(n) for n in verdict.replace(" ", "").split(",") if n.isdigit()]
    return 1 / min(relevant) if relevant else 0.0


@traceable(name="rag_answer")
def answer_question(question, vector_store):
    # ---------- 6. Retrieval ----------
    # Find the K chunks most similar to the question
    results = vector_store.similarity_search(question, k=K)
    context = "\n\n".join(doc.page_content for doc in results)

    # ---------- 7. Response ----------
    # Give the retrieved context + question to the LLM
    prompt = (
        "You are a helpful assistant that answers questions about the PDF documents "
        "(auto insurance and AI evolution/automation across industries). "
        "If the user greets you or asks what you can do (e.g. 'hi', 'how are you', "
        "'what can you do for me'), reply with a short friendly message explaining that you "
        "answer questions about these PDFs, and suggest a couple of example questions. "
        "If the question is unrelated to the PDFs (out of scope), politely say you can only help "
        "with questions about these documents, and do not answer it. "
        "Otherwise, answer the question using only the context below. "
        "Give a detailed, well-structured explanation: start with a direct answer, then explain "
        "the key points with relevant details, numbers and examples from the context, "
        "using bullet points where helpful, and a markdown table when comparing items or listing "
        "several attributes (or whenever the user asks for a table). "
        "When a question asks to differentiate or compare, answer in a table format. "
        "If the answer is not in the context, say you don't know.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    answer = llm.invoke(prompt).content

    # ---------- Retrieval evaluation (hidden from the UI) ----------
    # The reciprocal rank is saved on the LangSmith trace under metadata "reciprocal_rank"
    get_current_run_tree().add_metadata({"reciprocal_rank": judge_retrieval(question, results)})
    return answer, results


# ---------- 8. Chatbot UI ----------
# Centered title with an animated (bouncing) robot icon on each side
st.markdown(
    """
    <style>
    @keyframes bounce { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-12px); } }
    .title-row { display: flex; justify-content: center; align-items: center; gap: 20px; }
    .title-row h1 { margin: 0; }
    .title-icon { font-size: 3rem; animation: bounce 1.2s ease-in-out infinite; }
    </style>
    <div class="title-row">
        <span class="title-icon">🤖</span>
        <h1>RAG Chatbot</h1>
        <span class="title-icon" style="animation-delay: 0.6s;">🤖</span>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.spinner("Indexing PDFs..."):
    store = build_vector_store()

# Keep chat history across reruns
if "messages" not in st.session_state:
    st.session_state.messages = []
    # One thread_id per chat session; LangSmith uses it to group all questions into one conversation
    st.session_state.thread_id = str(uuid.uuid4())

def show_sources(results):
    # Show which chunks were retrieved (file, page) so retrieval quality can be checked by eye
    with st.expander("Data Reference"):
        for rank, doc in enumerate(results, start=1):
            st.markdown(f"**{rank}. {os.path.basename(doc.metadata['source'])}, page {doc.metadata['page'] + 1}**")
            st.caption(doc.page_content[:300])


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if "sources" in msg:
            show_sources(msg["sources"])

if question := st.chat_input("Ask a question"):
    st.chat_message("user").write(question)
    st.session_state.messages.append({"role": "user", "content": question})

    answer, sources = answer_question(
        question, store, langsmith_extra={"metadata": {"thread_id": st.session_state.thread_id}}
    )
    with st.chat_message("assistant"):
        st.write(answer)
        show_sources(sources)
    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
