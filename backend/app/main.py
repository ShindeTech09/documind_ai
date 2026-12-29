from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.app.core.database import Base, engine
import backend.app.models
from backend.app.api.routes.documents import router as documents
from backend.app.api.routes.search import router as search
from backend.app.api.routes.jobs import router as jobs
Base.metadata.create_all(engine)
app=FastAPI(title='DocuMind AI',version='2.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:8000','http://127.0.0.1:8000','http://localhost:3000'],allow_methods=['GET','POST','DELETE'],allow_headers=['*'])
app.include_router(documents,prefix='/api')
app.include_router(search,prefix='/api')
app.include_router(jobs,prefix='/api')
@app.get('/api/health')
def health(): return {'status':'healthy'}

UI_DIR = Path(__file__).resolve().parents[2] / 'frontend' / 'out'
if UI_DIR.exists():
    app.mount('/',StaticFiles(directory=str(UI_DIR),html=True),name='ui')
