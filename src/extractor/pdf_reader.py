"""Read catalogue PDFs: turn pages into images so OCR can read them."""
from pathlib import Path

import pymupdf  # PyMuPDF is imported with the name "fitz"


def page_to_image(pdf_path, page_number, dpi=200, out_dir="output/pages"):
    """Render one page of a PDF as a PNG image and return the image's path.

    page_number starts at 1, like the page numbers you see in a PDF viewer.
    """
    out_folder = Path(out_dir)
    out_folder.mkdir(parents=True, exist_ok=True)   # create the folder if missing

    with pymupdf.open(pdf_path) as doc:             # open the PDF (closes automatically)
        page = doc[page_number - 1]                  # Python counts from 0, so page 1 is doc[0]
        pixmap = page.get_pixmap(dpi=dpi)            # draw the page as an image
        image_path = out_folder / f"{Path(pdf_path).stem}_p{page_number}.png"
        pixmap.save(image_path)

    return image_path
import pytesseract
from PIL import Image
def ocr_image(image_path):
    """Read all the text in an image with Tesseract OCR and return it as a string."""
    image = Image.open(image_path)
    return pytesseract.image_to_string(image)
def list_images(pdf_path, page_number):
    """Return the bounding box (x0, y0, x1, y1) of every picture on a page, in PDF points."""
    with pymupdf.open(pdf_path) as doc:
        page = doc[page_number - 1]
        boxes = [tuple(round(v) for v in info["bbox"]) for info in page.get_image_info()]
    return boxes
if __name__ == "__main__":
    saved = page_to_image("samples/catalogue_3.pdf", 10)
    print("Saved:", saved)

    text = ocr_image(saved)
    print("----- OCR text -----")
    print(text)
    