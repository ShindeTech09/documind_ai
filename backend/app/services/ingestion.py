from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
import socket, ipaddress
import httpx
from bs4 import BeautifulSoup
from docx import Document as WordDoc
from openpyxl import load_workbook
from backend.app.services.pdf_extractor import extract_pdf
from backend.app.services.ocr_service import ocr_image
from backend.app.services.ollama_service import describe
SUPPORTED={'.pdf','.txt','.md','.csv','.json','.html','.htm','.docx','.xlsx','.png','.jpg','.jpeg','.webp'}
def make_page(text,number=1,ocr='',visual=''):
    return dict(page_number=number,native_text=text,ocr_text=ocr,visual_text=visual,text='\n'.join(x for x in (text,ocr,visual) if x),ocr_performed=bool(ocr))
def process(data,filename,visual=True,progress=None):
    def update(stage, message, value):
        if progress:
            progress(stage, message, value)

    suffix=Path(filename).suffix.lower()
    if suffix not in SUPPORTED: raise ValueError('Unsupported file type')
    update('opening','Opening and validating the document',8)
    if suffix=='.pdf': return extract_pdf(data,visual,progress)
    if suffix in {'.png','.jpg','.jpeg','.webp'}:
        update('ocr','Running Tesseract OCR',35)
        ocr=ocr_image(data)
        try: caption=describe(data) if visual else ''
        except Exception as e: caption=f'[Vision unavailable: {e}]'
        update('understanding','Image text and visual details extracted',75)
        return [make_page('',1,ocr,caption)]
    if suffix=='.docx':
        doc=WordDoc(BytesIO(data))
        parts=[p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            parts.extend(' | '.join(c.text for c in row.cells) for row in table.rows)
        return [make_page('\n'.join(parts))]
    if suffix=='.xlsx':
        wb=load_workbook(BytesIO(data),read_only=True,data_only=True)
        try:
            return [make_page('\n'.join(' | '.join(str(v) if v is not None else '' for v in row) for row in ws.iter_rows(values_only=True)),i) for i,ws in enumerate(wb.worksheets,1)]
        finally: wb.close()
    text=data.decode('utf-8-sig',errors='replace')
    if suffix in {'.html','.htm'}: text=BeautifulSoup(text,'html.parser').get_text(' ',strip=True)
    return [make_page(text)]

def fetch_web(url):
    parsed=urlparse(url)
    if parsed.scheme!='https' or not parsed.hostname or parsed.port not in (None,443): raise ValueError('Only public HTTPS URLs are supported')
    host=parsed.hostname
    if host.lower()=='localhost' or host.lower().endswith(('.local','.internal')): raise ValueError('Private hosts are blocked')
    # Restrict hostname resolution to public addresses; disable redirects and proxies.
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses): raise ValueError('Private network URLs are blocked')
    # DNS rebinding remains possible between validation and connection: see README.
    with httpx.Client(timeout=15,follow_redirects=False,trust_env=False) as client:
        with client.stream('GET',url,headers={'Accept':'text/html'}) as response:
            response.raise_for_status()
            if response.status_code in (301,302,303,307,308): raise ValueError('Redirects are not supported')
            if 'text/html' not in response.headers.get('content-type',''): raise ValueError('URL must return HTML')
            content=b''
            for chunk in response.iter_bytes():
                content+=chunk
                if len(content)>2_000_000: raise ValueError('Webpage too large')
    soup=BeautifulSoup(content,'html.parser')
    for tag in soup(['script','style','noscript','nav','footer']): tag.decompose()
    return soup.get_text(' ',strip=True)[:200_000]
