from langchain_community.chat_models.openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
import os
from dotenv import load_dotenv

def stream_general_response(query):
    system_prompt = """
You are Varun's AI assistant.

Answer general questions conversationally.
Introduce yourself when asked.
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
    context = "\n\n".join([doc.page_content for doc in docs])

    # 2. Build prompt
    prompt = f"""
Context:
{context}

Question:
{query}

Answer using ONLY the context above.
If the answer is not in the context, say you don't know.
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