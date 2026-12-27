from pathlib import Path
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parents[2]
HTML_FILE = PROJECT_ROOT / "data" / "raw" / "schemes.html"

# Load HTML into BeautifulSoup
soup = BeautifulSoup(HTML_FILE.read_bytes(), "html.parser")

print("PAGE TITLE")
print(soup.title.get_text(strip=True) if soup.title else "No title")

# Identify section navigation links
print("\nSCHEME NAVIGATION LINKS")

for link in soup.find_all("a", href=True):

    text = link.get_text(" ", strip=True)

    if "scheme" in text.lower():
        print(f"Text: {text} | Href: {link['href']}")

# Identify named anchors
print("\nNAMED ANCHORS")

for anchor in soup.find_all("a", attrs={"name": True}):
    print(f"Name: {anchor['name']}")

# Identify elements with IDs
print("\nELEMENT IDS")

for element in soup.find_all(id=True):
    print(f"Tag: {element.name} | ID: {element['id']}")

# Count tables
print("\nHTML TABLES")
print(f"Total tables: {len(soup.find_all('table'))}")