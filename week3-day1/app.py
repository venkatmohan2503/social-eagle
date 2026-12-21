import streamlit as st

from ask import answer_with_facts

st.set_page_config(page_title="RAG-Knowledge_Graph")
st.title("RAG-Knowledge_Graph")
st.caption("Ask questions about the knowledge graph already stored in Neo4j.")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.write("Each question is answered independently using the existing knowledge graph.")
    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("facts"):
            with st.expander("Graph facts used"):
                st.text(message["facts"])

if question := st.chat_input("Ask a question"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the knowledge graph..."):
                response, facts = answer_with_facts(question)
        except Exception as exc:
            st.error("Could not answer the question. Check the Neo4j connection and API settings.")
            st.exception(exc)
        else:
            st.markdown(response)
            if facts:
                with st.expander("Graph facts used"):
                    st.text(facts)
            st.session_state.messages.append(
                {"role": "assistant", "content": response, "facts": facts}
            )
