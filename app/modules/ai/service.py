import json
import os

from groq import Groq

from app.modules.ai.schemas import WorkspaceSuggestion


def generate_response(message: str) -> str:
    client = Groq(
        api_key=os.getenv("GROQ_API_KEY"),
        timeout=30.0,
        max_retries=2,
    )

    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful AI assistant for KnowFlow AI.",
            },
            {
                "role": "user",
                "content": message,
            },
        ],
        temperature=0.3,
        max_completion_tokens=500,
    )

    return completion.choices[0].message.content or ""

def generate_workspace_suggestion(
    description: str,
) -> WorkspaceSuggestion:
    client = Groq(
        api_key=os.getenv("GROQ_API_KEY"),
        timeout=30.0,
        max_retries=2,
    )

    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You generate workspace organization suggestions. "
                    "Respond with a valid JSON object containing exactly "
                    "these fields: workspace_name, description, "
                    "suggested_categories. "
                    "suggested_categories must contain 2 to 6 strings. "
                    "Do not include Markdown or explanations."
                ),
            },
            {
                "role": "user",
                "content": description,
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
        max_completion_tokens=500,
    )

    content = completion.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response")

    data = json.loads(content)

    return WorkspaceSuggestion.model_validate(data)