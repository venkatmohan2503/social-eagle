# News Q&A App

Ask a question about the news and get an AI-generated summary with links to the articles searched.

The app uses Tavily to find up to eight news results and an OpenAI model to produce a headline, summary, and key points. Follow-up questions use the previous question to help form a new search. Chat history lasts for the current Streamlit session and can be cleared with the **Clear** button.

## Setup

1. Open a terminal in the `week2-day5` folder and create a virtual environment (Python 3.11 or newer recommended):

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\Scripts\activate`.

2. Install the dependencies:

   ```bash
   pip install streamlit tavily-python python-dotenv langchain langchain-openai pydantic
   ```

3. Add the following settings to the existing `.env` file in this folder:

   ```dotenv
   OPENAI_API_KEY=your_openai_api_key
   TAVILY_API_KEY=your_tavily_api_key
   MODEL=openai:gpt-4o-mini
   ```

   Use a model available to your OpenAI account. Keep `.env` private and do not commit your keys.

## Run

```bash
streamlit run news_app.py
```

Open the local URL printed in the terminal, typically http://localhost:8501. Enter a question such as “What is the latest news about artificial intelligence?” Press **Ctrl+C** in the terminal to stop the app.

The first question requires an internet connection and working Tavily and OpenAI keys. Both services may charge for usage. The search query is sent to Tavily; the question and retrieved article text are sent to the model provider. The listed links are all articles searched, not necessarily citations supporting each individual claim.

## Troubleshooting

- **Missing key or model error:** Check `OPENAI_API_KEY`, `TAVILY_API_KEY`, and `MODEL` in `.env`, then restart the app.
- **Search or model error:** Check your internet connection, API key validity, service quota, and model access. The app displays the error on screen.
- **Missing package:** Activate the virtual environment and rerun the install command above.
