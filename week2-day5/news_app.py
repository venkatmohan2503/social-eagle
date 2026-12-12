# NEWS Q&A APP
# How it works: you ask a question -> the app searches the news ->
# an AI model reads the articles -> you get a short, organised answer.


# ---- TOOLBOX: ready-made tools this app borrows ----
import os                                             # reads your saved settings

import streamlit as st                                # creates the web page
from tavily import TavilyClient                       # searches the news
from dotenv import load_dotenv                        # opens your .env file
from langchain.chat_models import init_chat_model     # talks to the AI model
from pydantic import BaseModel                        # describes a form to fill in


# ---- KEYS: load the secret keys and model name from the .env file ----
load_dotenv()


# ---- ANSWER FORM: the AI must fill in these three boxes every time ----
class NewsAnswer(BaseModel):
    headline: str             # a one-line title
    summary: str              # a short explanation
    key_points: list[str]     # the main facts as a list


# ---- STEP 1, SEARCH: find up to 8 news articles about a topic ----
def search_news(query):
    tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])     # connect to Tavily
    response = tavily.search(query, topic="news", max_results=8)    # ask for news
    return response["results"]                                      # hand back the articles


# ---- STEP 2, UNDERSTAND: make a follow-up question complete ----
# Example: "What did he say?" becomes a search that includes the person's name
def make_search_topic(ai, question, history):
    if not history:           # first question: use it as it is
        return question

    last_question = history[-1]["question"]
    request = (
        f"Previous question: {last_question}\n"
        f"New question: {question}\n"
        "Write a short news search for the new question. Reply with the search only."
    )
    return ai.invoke(request).text


# ---- STEP 3, ANSWER: give the AI the articles and ask it to fill in the form ----
def get_answer(ai, topic, question, articles):
    # Put all the articles into one block of text
    reading_material = ""
    for article in articles:
        reading_material += f"{article['title']}\n{article['content']}\n\n"

    request = (
        "Answer the question using only these articles. "
        "If they don't answer it, say so.\n\n"
        f"Question: {question}\nTopic: {topic}\n\n{reading_material}"
    )
    return ai.with_structured_output(NewsAnswer).invoke(request)


# ---- SMALL FIX: stop dollar signs from being shown as maths ----
def clean(text):
    return text.replace("$", "\\$")


# ---- SCREEN: show one question and its answer ----
def show(chat):
    # Your question
    with st.chat_message("user"):
        st.write(clean(chat["question"]))

    # The AI's answer, followed by links to the articles it was given
    with st.chat_message("assistant"):
        answer = chat["answer"]
        st.subheader(clean(answer.headline))
        st.write(clean(answer.summary))
        for point in answer.key_points:
            st.markdown(f"- {clean(point)}")

        st.markdown("**Articles searched**")
        for article in chat["articles"]:
            st.markdown(f"- [{clean(article['title'])}]({article['url']})")


# ---- CLEAR: forget all earlier questions and answers ----
def clear_screen():
    st.session_state.history = []


# ---- PAGE TITLE ----
st.title("News app..What do you like to ask")


# ---- MEMORY: start an empty list the first time the page opens ----
if "history" not in st.session_state:
    clear_screen()


# ---- EARLIER CHAT: show previous questions and answers again ----
for chat in st.session_state.history:
    show(chat)


# ---- QUESTION BOX: stays at the bottom of the page ----
question = st.chat_input("Ask about the news")


# ---- NEW QUESTION: runs when you press Enter ----
if question:
    try:
        with st.spinner("Searching and reading the news..."):
            ai = init_chat_model(os.environ["MODEL"])                       # pick the AI model
            topic = make_search_topic(ai, question, st.session_state.history)
            articles = search_news(topic)                                   # search
            answer = get_answer(ai, topic, question, articles)              # answer

        chat = {"question": question, "answer": answer, "articles": articles}
        st.session_state.history.append(chat)   # remember it
        show(chat)                              # display it

    # If anything goes wrong (no internet, wrong key, no results), say so
    except Exception as error:
        st.error(f"Something went wrong: {error}")


# ---- CLEAR BUTTON: appears once there is something to clear ----
if st.session_state.history:
    st.button("Clear", on_click=clear_screen)