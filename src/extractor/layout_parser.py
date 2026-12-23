"""Layout-aware parser: uses where pictures and labels sit on the page to match sizes."""
import pytesseract
from PIL import Image

from .pdf_reader import list_images
from .rule_parser import find_sizes

TILE_RATIOS = (1.0, 2.0)  # tile shapes: square (600x600) and 1:2 (800x1600, 600x1200)
RATIO_TOLERANCE = 0.1     # accept e.g. 1.9 to 2.1
MAX_TILE_WIDTH = 300      # tile swatches are small; room photos are much wider
LABEL_GAP = 40            # a label must start within 40 points below its picture


def ocr_words_with_boxes(image_path, dpi):
    """OCR an image and return every word with its box, converted to PDF points."""
    data = pytesseract.image_to_data(Image.open(image_path), output_type=pytesseract.Output.DICT)
    scale = 72 / dpi    # pixels -> PDF points
    words = []
    for i, text in enumerate(data["text"]):
        if text.strip():
            x0, y0 = data["left"][i] * scale, data["top"][i] * scale
            x1, y1 = x0 + data["width"][i] * scale, y0 + data["height"][i] * scale
            words.append({"text": text.strip(), "box": (x0, y0, x1, y1)})
    return words


def is_tile_picture(box):
    """A tile swatch is small and has the shape of a tile (square or 1:2)."""
    x0, y0, x1, y1 = box
    width, height = x1 - x0, y1 - y0
    ratio = height / width
    right_shape = any(abs(ratio - r) <= RATIO_TOLERANCE for r in TILE_RATIOS)
    return right_shape and width <= MAX_TILE_WIDTH


def column_right_edge(picture, pictures):
    """Where this picture's label area ends: the left edge of the next picture in the same row."""
    px0, _, px1, py1 = picture
    same_row_to_the_right = [b[0] for b in pictures if abs(b[3] - py1) < 5 and b[0] > px0]
    return min(same_row_to_the_right, default=px1 + (px1 - px0))


def label_rows_under(picture, pictures, words):
    """The text rows directly under a picture, top to bottom, each row read left to right."""
    px0, _, _, py1 = picture
    right_edge = column_right_edge(picture, pictures)
    mine = [w for w in words
            if 0 <= w["box"][1] - py1 <= LABEL_GAP and px0 - 5 <= w["box"][0] < right_edge - 5]

    rows = []
    for word in sorted(mine, key=lambda w: w["box"][1]):
        if rows and abs(word["box"][1] - rows[-1][0]["box"][1]) < 4:   # same height = same row
            rows[-1].append(word)
        else:
            rows.append([word])
    return [" ".join(w["text"] for w in sorted(row, key=lambda w: w["box"][0])) for row in rows]


def size_for_each_picture(pictures, page_sizes):
    """Work out each picture's size from its width and height, using the biggest picture as the scale."""
    if not pictures or not page_sizes:
        return {}
    # "800x1600" -> (800, 1600)
    dims = {size: tuple(int(n) for n in size.split("x")) for size in page_sizes}
    biggest_picture = max(x1 - x0 for x0, _, x1, _ in pictures)
    points_per_mm = biggest_picture / max(w for w, _ in dims.values())

    result = {}
    for x0, y0, x1, y1 in pictures:
        est_w, est_h = (x1 - x0) / points_per_mm, (y1 - y0) / points_per_mm
        result[(x0, y0, x1, y1)] = min(
            dims, key=lambda size: abs(dims[size][0] - est_w) + abs(dims[size][1] - est_h))
    return result


def parse_page(pdf_path, pdf_page, image_path, ocr_text, dpi=200):
    words = ocr_words_with_boxes(image_path, dpi)
    pictures = [b for b in list_images(pdf_path, pdf_page) if is_tile_picture(b)]
    sizes = size_for_each_picture(pictures, find_sizes(ocr_text))
    products = []

    for picture in sorted(pictures, key=lambda b: (b[1], b[0])):
        rows = label_rows_under(picture, pictures, words)
        if len(rows) < 2:
            continue                     # a tile with no name + finish label underneath
        finish_text = " | ".join(rows[1:])
        products.append({
            "name": rows[0],
            "size_mm": sizes.get(picture),
            "finishes": [part.strip() for part in finish_text.split("|") if part.strip()],
            "pdf_page": pdf_page,
        })

    return products