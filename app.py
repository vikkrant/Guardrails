import os
from typing import List, Literal, Optional

import nltk
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel

from guardrails.validator.main import DetectPII


# Ensure NLTK sentence tokenizer is available for DetectPII
try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt")


load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY is not set. Please configure it in your .env file."
    )

client = OpenAI(api_key=OPENAI_API_KEY)

app = FastAPI(
    title="ChatGPT Guardrails Demo (FastAPI)",
    description="Simple FastAPI server calling ChatGPT with PII guardrails on inputs and outputs.",
    version="1.0.0",
)


# Instantiate the PII detector using local Presidio engines
detect_pii = DetectPII(pii_entities="pii")

# Use the same entity set as defined in the validator
PII_ENTITIES = DetectPII.PII_ENTITIES_MAP["pii"]


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]


class ChatResponseMessage(BaseModel):
    role: str
    content: str


class ChatResponse(BaseModel):
    id: str
    model: str
    created: int
    message: ChatResponseMessage


def anonymize_text(text: str) -> str:
    """Run text through the DetectPII guardrail and return anonymized text."""
    if not text:
        return text
    anonymized = detect_pii.get_anonymized_text(text, PII_ENTITIES)
    return anonymized


@app.get("/")
async def healthcheck():
    return {
        "status": "ok",
        "message": "ChatGPT guardrails FastAPI server is running.",
        "endpoints": {
            "chat": {
                "method": "POST",
                "path": "/chat",
                "bodyExample": {
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": "Hello!"},
                    ]
                },
            }
        },
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not request.messages:
        raise HTTPException(status_code=400, detail="`messages` must be a non-empty array.")

    # Apply PII guardrails to all incoming message contents
    sanitized_messages = []
    for msg in request.messages:
        sanitized_content = anonymize_text(msg.content)
        sanitized_messages.append({"role": msg.role, "content": sanitized_content})

    try:
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=sanitized_messages,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to call ChatGPT API: {str(e)}",
        ) from e

    # Extract the assistant message and apply PII guardrails on output
    choice = completion.choices[0].message
    content: Optional[str] = getattr(choice, "content", None) or ""
    sanitized_output = anonymize_text(content)

    return ChatResponse(
        id=completion.id,
        model=completion.model,
        created=completion.created,
        message=ChatResponseMessage(role="assistant", content=sanitized_output),
    )

