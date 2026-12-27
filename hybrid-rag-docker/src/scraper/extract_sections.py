from pathlib import Path
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
HTML_FILE = RAW_DIR / "schemes.html"

soup = BeautifulSoup(
    HTML_FILE.read_bytes(),
    "html.parser"
)


def normalize(text):
    return " ".join(str(text).split()).casefold()


def find_section_block(anchor, parent):

    block = anchor

    while block.parent is not parent:
        block = block.parent

    return block


def extract_tamil_nadu(html):

    section = BeautifulSoup(html, "html.parser")
    nodes = list(section.find_all(string=True))

    # Locate Tamil Nadu heading
    start_index = next(
        (
            i for i, node in enumerate(nodes)
            if normalize(node) == "tamil nadu"
        ),
        None
    )

    if start_index is None:
        raise ValueError("Tamil Nadu heading not found.")

    # Locate Kerala heading
    end_index = next(
        (
            i for i in range(start_index + 1, len(nodes))
            if normalize(nodes[i]) == "kerala"
        ),
        None
    )

    if end_index is None:
        raise ValueError("Kerala heading not found.")

    start_node = nodes[start_index]
    end_node = nodes[end_index]

    # Remove Kerala, Karnataka and following content
    current = end_node

    while current is not section:

        for sibling in list(current.next_siblings):
            sibling.extract()

        current = current.parent

    end_node.extract()

    # Remove content before Tamil Nadu
    current = start_node

    while current is not section:

        for sibling in list(current.previous_siblings):
            sibling.extract()

        current = current.parent

    return str(section)


# Identify state and central anchors
state_anchor = soup.find("a", id="sls")
central_anchor = soup.find("a", id="cs")

if state_anchor is None or central_anchor is None:
    raise ValueError("Scheme anchors not found.")

# Find shared parent container
central_parents = list(central_anchor.parents)

common_parent = next(
    parent for parent in state_anchor.parents
    if any(parent is p for p in central_parents)
)

state_block = find_section_block(
    state_anchor, common_parent
)

central_block = find_section_block(
    central_anchor, common_parent
)

children = list(common_parent.children)

state_index = next(
    i for i, child in enumerate(children)
    if child is state_block
)

central_index = next(
    i for i, child in enumerate(children)
    if child is central_block
)

if state_index >= central_index:
    raise ValueError("Unexpected section order.")

# Extract original state section
state_html = "".join(
    str(child)
    for child in children[state_index:central_index]
)

# Retain Tamil Nadu only
tamil_nadu_html = extract_tamil_nadu(state_html)

# Extract central schemes
central_html = "".join(
    str(child)
    for child in children[central_index:]
)

# Save HTML using existing filenames
state_file = RAW_DIR / "state_schemes.html"
central_file = RAW_DIR / "central_schemes.html"

state_file.write_text(
    tamil_nadu_html,
    encoding="utf-8"
)

central_file.write_text(
    central_html,
    encoding="utf-8"
)

# Validate extraction
for file in [state_file, central_file]:

    section = BeautifulSoup(
        file.read_text(encoding="utf-8"),
        "html.parser"
    )

    text = section.get_text(" ", strip=True)

    print(f"\nFile: {file.name}")
    print(f"Characters: {len(text)}")
    print(f"Tables: {len(section.find_all('table'))}")
    print(f"Start: {text[:150]}")
    print(f"End: {text[-150:]}")

print("\nExtraction completed successfully.")