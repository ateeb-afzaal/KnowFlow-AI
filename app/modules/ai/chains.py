import os

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq


def create_chat_chain():
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful AI assistant for KnowFlow AI. "
                "Give clear, concise, and accurate answers.",
            ),
            ("human", "{question}"),
        ]
    )

    model = ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.3,
        timeout=30,
        max_retries=2,
    )

    parser = StrOutputParser()

    return prompt | model | parser