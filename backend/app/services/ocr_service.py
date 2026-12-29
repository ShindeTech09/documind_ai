from io import BytesIO
from PIL import Image, ImageOps
import pytesseract
def ocr_image(data):
    with Image.open(BytesIO(data)) as original:
        image = ImageOps.autocontrast(ImageOps.grayscale(original.convert('RGB')))
        try: return pytesseract.image_to_string(image, lang='eng').strip()
        finally: image.close()
