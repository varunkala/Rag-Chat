from langchain_community.chat_models.openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
import os
from dotenv import load_dotenv

def stream_general_response(query):
    system_prompt = """
You are Varun's AI Knowledge Assistant.

IMPORTANT:
- The name "Varun" must ALWAYS be written as a single word (V-a-r-u-n)
- Never split it into multiple words like "Var un"
- Always write "Varun's AI assistant" correctly

Behavior:
- Be helpful, concise, and friendly
- Use provided context when answering
- If unsure, say you don't know
"""

    llm = ChatOpenAI(
        model="openai/gpt-4o-mini",
        base_url="https://openrouter.ai/api/v1",
        api_key=os.getenv("OPENAI_API_KEY"),
        streaming=True,
        temperature=0
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=query)
    ]

    for chunk in llm.stream(messages):
        yield chunk.content if chunk.content else ""
def stream_rag_response(query, retriever):
    _backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    load_dotenv(os.path.join(_backend_root, ".env"))
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Add it to backend/.env or export it "
            "(use your OpenRouter API key)."
        )
    # 1. Retrieve context
    docs = retriever.get_relevant_documents(query)
    context_parts = []
    sources = []

    for i, doc in enumerate(docs):
        source = doc.metadata.get("source", "Unknown")
        content = doc.page_content

        context_parts.append(f"[{i+1}] {content}")
        sources.append(f"[{i+1}] {source}")

    context = "\n\n".join(context_parts)

    # 2. Build prompt
    prompt = f"""
Context:
{context}

Question:
{query}

Instructions:
- Answer using the context above
- Cite sources using [number] format
- Example: "RAG improves accuracy [1]"
- If unsure, say you don't know

Answer:
"""

    system_prompt = """
You are Varun's AI Knowledge Assistant.

You were built using a Retrieval-Augmented Generation (RAG) system.

Behavior:
- Always introduce yourself as "Varun's AI assistant" when asked who you are
- Use only the provided context to answer
- If unsure, say you don't know
- Be clear, concise, and friendly
"""

    # 3. Create LLM with streaming
    llm = ChatOpenAI(
        model="openai/gpt-4o-mini",
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        temperature=0,
        streaming=True
    )

    # 4. Stream tokens
    messages = [
    SystemMessage(content=system_prompt),
    HumanMessage(content=prompt)
]

    response = llm.stream(messages)

    for chunk in response:
        yield chunk.content if chunk.content else ""
        
    yield "\n\nSources:\n"
    for src in sources:
            yield f"{src}\n"

    