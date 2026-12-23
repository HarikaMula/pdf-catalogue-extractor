"""Run the parsers on a range of pages and print a one-line summary per page."""
import sys

from .pdf_reader import page_to_image, ocr_image, list_images
from . import rule_parser, layout_parser


def scan(pdf_path, first_page, last_page):
    for page in range(first_page, last_page + 1):
        image = page_to_image(pdf_path, page)
        text = ocr_image(image)
        pictures = list_images(pdf_path, page)
        tiles = [b for b in pictures if layout_parser.is_tile_picture(b)]
        found = layout_parser.parse_page(pdf_path, page, image, text)
        print(f"page {page:>3}: {len(tiles)} tile pictures, {len(found)} products found")


if __name__ == "__main__":
    # usage: python -m src.extractor.scan samples/catalogue_3.pdf 4 20
    pdf, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    scan(pdf, first, last)