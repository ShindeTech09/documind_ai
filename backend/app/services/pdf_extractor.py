from io import BytesIO
import pymupdf
from backend.app.services.ocr_service import ocr_image
from backend.app.services.ollama_service import describe

def extract_pdf(data, visual=True, progress=None):
    def update(stage, message, value):
        if progress:
            progress(stage, message, value)

    result=[]
    with pymupdf.open(stream=data, filetype='pdf') as doc:
        if doc.needs_pass: raise ValueError('Encrypted PDFs are not supported')
        if len(doc)>1000: raise ValueError('PDF exceeds 1000-page limit')
        update('pdf',f'Starting PDF with {len(doc)} pages',10)
        for number,page in enumerate(doc,1):
            progress_value=10+int((number-1)/len(doc)*55)
            update('reading',f'Reading page {number} of {len(doc)}',progress_value)
            native=page.get_text('text', sort=True).strip()
            ocr=[]; visuals=[]
            # Image blocks preserve location, including mixed native text/image pages.
            blocks=page.get_text('dict')['blocks']
            images=[b for b in blocks if b['type']==1 and b.get('image')]
            if images:
                for b in images[:8]:
                    raw=b['image']
                    try: ocr.append(ocr_image(raw))
                    except Exception as e: ocr.append(f'[OCR error: {e}]')
                    if visual:
                        update('vision',f'Asking Ollama to understand an image on page {number}',progress_value+3)
                        try: visuals.append(describe(raw))
                        except Exception as e: visuals.append(f'[Vision unavailable: {e}]')
            elif not native:
                # Full-page raster for image-only or vector-based scans.
                pix=page.get_pixmap(dpi=200, alpha=False)
                raw=pix.tobytes('png')
                ocr.append(ocr_image(raw))
                if visual:
                    try: visuals.append(describe(raw))
                    except Exception as e: visuals.append(f'[Vision unavailable: {e}]')
            ocr_text='\n'.join(x for x in ocr if x)
            visual_text='\n'.join(x for x in visuals if x)
            combined='\n'.join(x for x in (native,ocr_text,visual_text) if x)
            result.append(dict(page_number=number,native_text=native,ocr_text=ocr_text,visual_text=visual_text,text=combined,ocr_performed=bool(ocr)))
    return result
