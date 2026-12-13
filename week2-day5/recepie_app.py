# RECIPE GENERATOR APP
# How it works: you ask for a dish -> an AI model writes a full recipe ->
# you get the ingredients and numbered steps. Ask a follow-up to tweak it.


# ---- TOOLBOX: ready-made tools this app borrows ----
import os                                             # reads your saved settings

import streamlit as st                                # creates the web page
from dotenv import load_dotenv                        # opens your .env file
from langchain.chat_models import init_chat_model     # talks to the AI model
from pydantic import BaseModel                        # describes a form to fill in


# ---- KEYS: load the secret key and model name from the .env file ----
load_dotenv()


# ---- RECIPE FORM: the AI must fill in these boxes every time ----
class Recipe(BaseModel):
    title: str                 # the dish name
    servings: str              # how many people it feeds, e.g. "4 servings"
    prep_time: str             # hands-on time, e.g. "15 minutes"
    cook_time: str             # time on the stove or in the oven
    ingredients: list[str]     # everything you need, with amounts
    steps: list[str]           # the method, in order
    tips: list[str]            # a few optional notes or swaps


# ---- MAKE A RECIPE: ask the AI to fill in the form ----
# If there is an earlier recipe, the new request tweaks it (e.g. "make it vegan").
def make_recipe(ai, request, previous_recipe):
    if previous_recipe is None:
        # First request: create a brand-new recipe
        instructions = (
            "Create a clear, home-cook recipe for this request. "
            "Use common ingredients and realistic amounts. "
            "Flag common allergens in the tips, and never suggest unsafe "
            "ingredients or methods.\n\n"
            f"Request: {request}"
        )
    else:
        # Follow-up: adjust the recipe we already have
        old = (
            f"{previous_recipe.title}\n"
            f"Ingredients: {', '.join(previous_recipe.ingredients)}\n"
            f"Steps: {' '.join(previous_recipe.steps)}"
        )
        instructions = (
            "Here is a recipe. Change it to meet the new request and return the "
            "full updated recipe. Flag common allergens in the tips, and never "
            "suggest unsafe ingredients or methods.\n\n"
            f"Recipe:\n{old}\n\nNew request: {request}"
        )

    # Ask for a reply in the Recipe form
    return ai.with_structured_output(Recipe).invoke(instructions)


# ---- SMALL FIX: stop dollar signs from being shown as maths ----
def clean(text):
    return text.replace("$", "\\$")


# ---- SCREEN: show one request and its recipe ----
def show(chat):
    # Your request
    with st.chat_message("user"):
        st.write(clean(chat["request"]))

    # The recipe
    with st.chat_message("assistant"):
        recipe = chat["recipe"]
        st.subheader(clean(recipe.title))
        st.caption(
            clean(f"{recipe.servings}  |  Prep {recipe.prep_time}  |  Cook {recipe.cook_time}")
        )

        st.markdown("**Ingredients**")
        for item in recipe.ingredients:
            st.markdown(f"- {clean(item)}")

        st.markdown("**Steps**")
        for number, step in enumerate(recipe.steps, 1):   # 1, 2, 3...
            st.markdown(f"{number}. {clean(step)}")

        if recipe.tips:
            st.markdown("**Tips**")
            for tip in recipe.tips:
                st.markdown(f"- {clean(tip)}")


# ---- CLEAR: forget all earlier requests and recipes ----
def clear_screen():
    st.session_state.history = []


# ---- PAGE TITLE ----
st.title("Recipe Generator")


# ---- MEMORY: start an empty list the first time the page opens ----
if "history" not in st.session_state:
    clear_screen()


# ---- EARLIER CHAT: show previous requests and recipes again ----
for chat in st.session_state.history:
    show(chat)


# ---- REQUEST BOX: stays at the bottom of the page ----
request = st.chat_input("What would you like to cook?")


# ---- NEW REQUEST: runs when you press Enter ----
if request:
    try:
        with st.spinner("Writing your recipe..."):
            ai = init_chat_model(os.environ["MODEL"])                 # pick the AI model
            # The last recipe, so follow-ups like "make it vegan" can tweak it
            previous_recipe = st.session_state.history[-1]["recipe"] if st.session_state.history else None
            recipe = make_recipe(ai, request, previous_recipe)        # write the recipe

        chat = {"request": request, "recipe": recipe}
        st.session_state.history.append(chat)   # remember it
        show(chat)                              # display it

    # If anything goes wrong (no internet, wrong key), say so
    except Exception as error:
        st.error(f"Something went wrong: {error}")


# ---- CLEAR BUTTON: appears once there is something to clear ----
if st.session_state.history:
    st.button("Clear", on_click=clear_screen)