import os
import sys
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    sys.exit("OPENAI_API_KEY not found. Check your .env file.")

FEED_URL = "https://feeds.bbci.co.uk/news/rss.xml"
MODEL = "gpt-4o-mini"
OUTPUT_FILE = "headlines.md"

response = requests.get(FEED_URL, timeout=10)
response.raise_for_status()
soup = BeautifulSoup(response.content, "xml")

client = OpenAI()

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    file.write("# BBC Headlines\n\n")
    file.write(f"Generated on {datetime.now():%Y-%m-%d %H:%M}. ")
    file.write("The summaries are AI-written, not BBC reporting.\n\n")

    for number, item in enumerate(soup.find_all("item", limit=5), start=1):
        headline = item.title.get_text(strip=True)
        description = item.description.get_text(strip=True) if item.description else ""
        link = item.link.get_text(strip=True)

        result = client.responses.create(
            model=MODEL,
            instructions=(
                "Write about 100 words explaining the topic of the news story. "
                "Take facts about the event only from the text provided. You may add "
                "general background, but don't invent names, figures or quotes. "
                "Use plain text."
            ),
            input=f"Headline: {headline}\nDescription: {description}",
        )

        file.write(f"## {number}. {headline}\n\n")
        file.write(f"{result.output_text.strip()}\n\n")
        file.write(f"[Read the BBC story]({link})\n\n")
        print(f"Added {number}: {headline}")

print(f"\nSaved to {OUTPUT_FILE}")