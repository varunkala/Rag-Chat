# import os
# import shutil

# from dotenv import load_dotenv
# from fastapi import FastAPI, HTTPException, UploadFile
# from fastapi.responses import RedirectResponse
# from openai import (
#     APIConnectionError,
#     APITimeoutError,
#     AuthenticationError,
#     OpenAIError,
#     RateLimitError,
# )

# from app.rag.chain import create_qa_chain
# from app.rag.ingest import load_and_split
# from app.rag.retriever import create_vector_store, get_retriever

# load_dotenv()

# app = FastAPI(title="RAG API", description="Upload documents and chat with retrieval-augmented answers.")

# db = None
# qa_chain = None

# DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


# @app.get("/", include_in_schema=False)
# def root():
#     return RedirectResponse(url="/docs")


# @app.post("/upload", tags=["RAG"], summary="Upload a document")
# async def upload_file(file: UploadFile):
#     os.makedirs(DATA_DIR, exist_ok=True)
#     safe_name = os.path.basename(file.filename or "upload.txt")
#     file_path = os.path.join(DATA_DIR, safe_name)

#     with open(file_path, "wb") as buffer:
#         shutil.copyfileobj(file.file, buffer)

#     docs = load_and_split(file_path)

#     global db, qa_chain
#     db = create_vector_store(docs)

#     retriever = get_retriever(db)
#     qa_chain = create_qa_chain(retriever)

#     return {"message": "File processed successfully"}


# @app.get("/chat", tags=["RAG"], summary="Ask a question about uploaded docs")
# def chat(q: str):
#     if not qa_chain:
#         return {"error": "Upload a document first"}

#     try:
#         result = qa_chain.invoke({"input": q})
#     except APITimeoutError as exc:
#         raise HTTPException(
#             status_code=504,
#             detail="The LLM request timed out.",
#         ) from exc
#     except APIConnectionError as exc:
#         raise HTTPException(
#             status_code=503,
#             detail=(
#                 "Could not connect to the LLM API (OpenRouter). "
#                 "Check network/VPN/firewall and that https://openrouter.ai is reachable."
#             ),
#         ) from exc
#     except AuthenticationError as exc:
#         raise HTTPException(
#             status_code=401,
#             detail="Invalid or missing OPENAI_API_KEY (use your OpenRouter key).",
#         ) from exc
#     except RateLimitError as exc:
#         raise HTTPException(
#             status_code=429,
#             detail="LLM rate limited; retry later.",
#         ) from exc
#     except OpenAIError as exc:
#         raise HTTPException(
#             status_code=502,
#             detail=str(exc),
#         ) from exc

#     answer = result.get("answer", "")
#     if hasattr(answer, "content"):
#         answer = answer.content

#     return {"response": answer}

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


# @app.get("/chat")
# def chat(q: str):
#     if not qa_chain:
#         return {"error": "Upload a document first"}

#     response = qa_chain.run(q)

#     return {"response": response}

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