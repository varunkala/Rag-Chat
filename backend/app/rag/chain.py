# from langchain.chains import create_retrieval_chain
# from langchain.chains.combine_documents import create_stuff_documents_chain
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_openai import ChatOpenAI


# def create_qa_chain(retriever):
#     llm = ChatOpenAI(
#         model="openai/gpt-4o-mini",
#         base_url="https://openrouter.ai/api/v1",
#         default_headers={
#             "HTTP-Referer": "http://localhost:8000",
#             "X-Title": "RAG-App",
#         },
#         timeout=30,
#         temperature=0,
#     )

#     system_prompt = (
#         "Use the following context to answer the question. "
#         "If the answer cannot be found in the context, say you don't know.\n\n"
#         "{context}"
#     )
#     prompt = ChatPromptTemplate.from_messages(
#         [
#             ("system", system_prompt),
#             ("human", "{input}"),
#         ]
#     )
#     question_answer_chain = create_stuff_documents_chain(llm, prompt)
#     return create_retrieval_chain(retriever, question_answer_chain)


import os

from dotenv import load_dotenv
from langchain.chains import RetrievalQA
from langchain_community.chat_models.openai import ChatOpenAI


def create_qa_chain(retriever):
    _backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    load_dotenv(os.path.join(_backend_root, ".env"))
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Add it to backend/.env or export it "
            "(use your OpenRouter API key)."
        )

    llm = ChatOpenAI(
        model="openai/gpt-4o-mini",
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        temperature=0,
    )

    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=retriever,
        chain_type="stuff"
    )

    return qa_chain