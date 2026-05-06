from langchain_community.document_loaders.text import TextLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.document_loaders.text import TextLoader
from langchain_community.document_loaders.pdf import PyPDFLoader
from langchain_community.document_loaders.csv_loader import CSVLoader
from langchain_community.document_loaders.word_document import UnstructuredWordDocumentLoader
import os
def load_documents(file_path):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".txt":
        loader = TextLoader(file_path, encoding="utf-8")

    elif ext == ".pdf":
        loader = PyPDFLoader(file_path)

    elif ext == ".csv":
        loader = CSVLoader(file_path)

    elif ext in [".docx", ".doc"]:
        loader = UnstructuredWordDocumentLoader(file_path)

    else:
        raise ValueError(f"Unsupported file type: {ext}")

    return loader.load()
def load_and_split(file_path):
    documents = load_documents(file_path)

    splitter = CharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    return splitter.split_documents(documents)