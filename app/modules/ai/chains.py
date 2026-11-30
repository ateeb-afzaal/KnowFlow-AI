import os

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from app.modules.ai.schemas import WorkspaceSuggestion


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

def create_workspace_suggestion_chain():
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an AI assistant for KnowFlow AI. "
                "Generate a clear workspace name, a useful description, "
                "and 2 to 6 relevant categories based on the user's request.",
            ),
            ("human", "{description}"),
        ]
    )

    model = ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.3,
        timeout=30,
        max_retries=2,
    )

    structured_model = model.with_structured_output(
        WorkspaceSuggestion,
        method="json_schema",
    )

    return prompt | structured_model