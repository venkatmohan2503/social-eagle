import requests
from pathlib import Path
from urllib.robotparser import RobotFileParser

URL = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html"
ROBOTS_URL = "https://agritech.tnau.ac.in/robots.txt"

USER_AGENT = "HybridRAGExplorer/1.0"
HEADERS = {"User-Agent": USER_AGENT}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_FILE = PROJECT_ROOT / "data" / "raw" / "schemes.html"


def download_page():

    # Check website crawling rules
    robots = requests.get(
        ROBOTS_URL,
        headers=HEADERS,
        timeout=30
    )

    if robots.status_code not in (404, 410):
        robots.raise_for_status()

        parser = RobotFileParser()
        parser.parse(robots.text.splitlines())

        if not parser.can_fetch(USER_AGENT, URL):
            raise PermissionError("Website disallows crawling this page.")

    # Download the website
    print("Downloading website...")

    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    # Create output directory if necessary
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save original HTML
    OUTPUT_FILE.write_bytes(response.content)

    print(f"HTTP status: {response.status_code}")
    print(f"File saved: {OUTPUT_FILE}")
    print(f"File size: {OUTPUT_FILE.stat().st_size} bytes")


if __name__ == "__main__":
    download_page()