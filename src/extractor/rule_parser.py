"""Rule-based parser: turn the OCR text of one catalogue page into product entries."""
import re

SIZE_PATTERN = re.compile(r"(\d{3,4})\s*[xX×]\s*(\d{3,4})\s*mm")

KNOWN_FINISHES = {
    "POLISH", "MICRO GRIT", "PREMIUM MATT", "MATT", "GLOSSY",
    "SATIN", "HIGH GLOSS", "CARVING", "ROCKER", "LAPATO",
}


def find_sizes(text):
    """Return every size on the page, for example ['800x1600', '600x1200']."""
    return [f"{width}x{height}" for width, height in SIZE_PATTERN.findall(text)]


def is_finish_line(line):
    """True if every part of the line, split by '|', is a known finish."""
    parts = [part.strip() for part in line.split("|")]
    return all(part in KNOWN_FINISHES for part in parts)


def parse_page(text, pdf_page):
    """Find products: a name line followed directly by a finish line."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    sizes = find_sizes(text)
    # Only fill in a size when the page has exactly one; otherwise we can't tell which is which.
    size = sizes[0] if len(sizes) == 1 else None
    products = []

    for current, following in zip(lines, lines[1:]):
        looks_like_name = "|" not in current and not is_finish_line(current)
        if looks_like_name and is_finish_line(following):
            products.append({
                "name": current,
                "size_mm": size,
                "finishes": [part.strip() for part in following.split("|")],
                "pdf_page": pdf_page,
            })

    return products
    
if __name__ == "__main__":
    import json
    from .pdf_reader import page_to_image, ocr_image

    page = 10
    image = page_to_image("samples/catalogue_3.pdf", page)
    text = ocr_image(image)
    products = parse_page(text, page)

    print(json.dumps(products, indent=2))
    print(f"Found {len(products)} products")