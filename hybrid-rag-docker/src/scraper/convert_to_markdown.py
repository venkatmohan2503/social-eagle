from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

SOURCE_URL = (
    "https://agritech.tnau.ac.in/"
    "expert_system/paddy/Schemes.html"
)

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# Custom converter to preserve paragraph separation
class SchemeMarkdownConverter(MarkdownConverter):

    def convert_div(self, el, text, *args, **kwargs):

        if not text.strip():
            return ""

        return "\n\n" + text.strip() + "\n\n"


def clean_layout_tables(soup):

    for table in list(soup.find_all("table")):

        # Only examine tables containing nested tables
        if table.find("table") is None:
            continue

        rows = [
            row for row in table.find_all("tr")
            if row.find_parent("table") is table
        ]

        # Identify layout tables containing one
        # populated cell per row
        is_layout = True

        for row in rows:

            cells = row.find_all(
                ["td", "th"],
                recursive=False
            )

            populated_cells = [
                cell for cell in cells
                if cell.get_text(strip=True)
                or cell.find("table")
            ]

            if len(populated_cells) > 1:
                is_layout = False
                break

        if not is_layout or not rows:
            continue

        # Identify layout elements without changing
        # the nested data tables
        layout_elements = [
            element
            for element in table.find_all(
                ["tbody", "thead", "tfoot",
                 "tr", "td", "th", "caption"]
            )
            if element.find_parent("table") is table
        ]

        # Convert layout containers to block elements
        table.name = "div"

        for element in layout_elements:
            element.name = "div"

    return soup


def convert_to_markdown(
    input_file,
    output_file,
    title,
    anchor,
    scheme_level
):

    soup = BeautifulSoup(
        input_file.read_text(encoding="utf-8"),
        "html.parser"
    )

    # Remove unnecessary elements
    for element in soup.find_all(["script", "style"]):
        element.decompose()

    # Remove page navigation links
    for link in soup.find_all("a"):

        if link.get_text(strip=True).lower() == "top":
            link.decompose()
            continue

        if link.get("href"):
            link["href"] = urljoin(
                SOURCE_URL,
                link["href"]
            )

    # Clean nested layout tables
    soup = clean_layout_tables(soup)

    # Convert HTML to Markdown
    converter = SchemeMarkdownConverter(
        heading_style="ATX",
        bullets="-"
    )

    markdown_content = converter.convert(
        str(soup)
    ).strip()

    if not markdown_content:
        raise ValueError(
            f"No content found in {input_file.name}"
        )

    extracted_at = datetime.now(
        timezone.utc
    ).isoformat()

    # Metadata for future RAG retrieval
    metadata = (
        f"# {title}\n\n"
        f"- Scheme Level: {scheme_level}\n"
        f"- Target Geography: Tamil Nadu\n"
        f"- Domain: Agriculture\n"
        f"- Source: {SOURCE_URL}{anchor}\n"
        f"- Extracted At: {extracted_at}\n"
        f"- Current Validity: Not verified\n"
        f"- Eligibility and applicability: "
        f"Refer to individual scheme details\n\n"
        "---\n\n"
    )

    output_file.write_text(
        metadata + markdown_content,
        encoding="utf-8"
    )

    nested_tables = sum(
        table.find("table") is not None
        for table in soup.find_all("table")
    )

    print(f"Created: {output_file.name}")
    print(f"Characters: {len(markdown_content)}")
    print(f"Remaining nested tables: {nested_tables}")
    print(f"Size: {output_file.stat().st_size} bytes\n")


convert_to_markdown(
    RAW_DIR / "state_schemes.html",
    PROCESSED_DIR / "state_schemes.md",
    "Tamil Nadu Agricultural Schemes",
    "#sls",
    "State"
)

convert_to_markdown(
    RAW_DIR / "central_schemes.html",
    PROCESSED_DIR / "central_schemes.md",
    "Central Government Agricultural Schemes",
    "#cs",
    "Central"
)

print("Markdown conversion completed successfully.")