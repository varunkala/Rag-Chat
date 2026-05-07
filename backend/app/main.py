import os
import shutil
import time
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile
from fastapi.responses import StreamingResponse
from app.rag.stream_chain import stream_general_response, stream_rag_response

_BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_BACKEND_ROOT, ".env"))

from app.rag.ingest import load_and_split
from app.rag.retriever import create_vector_store, get_retriever
from app.rag.chain import create_qa_chain
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = None
qa_chain = None


@app.post("/upload")
async def upload_file(file: UploadFile):
    file_path = f"app/data/{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    docs = load_and_split(file_path)

    global db, qa_chain
    db = create_vector_store(docs)

    retriever = get_retriever(db)
    qa_chain = create_qa_chain(retriever)

    return {"message": "File processed successfully"}

@app.get("/chat")
def chat(q: str):
    def generate():
        if db:
            retriever = db.as_retriever(search_kwargs={"k": 3})
            for token in stream_rag_response(q, retriever):
                yield f"data: {token}\n\n"
        else:
            # fallback: no RAG, just LLM
            for token in stream_general_response(q):
                yield f"data: {token}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )