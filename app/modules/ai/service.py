import os

from groq import Groq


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