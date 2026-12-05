import os
from typing import Type, TypeVar
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI

T = TypeVar("T", bound=BaseModel)

PRIMARY_MODEL = os.environ.get("GEMINI_PRIMARY_MODEL", "gemini-3.8-flash")
LITE_MODEL = os.environ.get("GEMINI_LITE_MODEL", "gemini-3.5-flash-lite")


def _ensure_api_key(api_key: str) -> None:
    if not api_key:
        raise ValueError("Missing Gemini API key. Add GEMINI_API_KEY in Streamlit Secrets or the sidebar.")
    os.environ["GEMINI_API_KEY"] = api_key
    os.environ["GOOGLE_API_KEY"] = api_key


def get_llm(api_key: str, model_name: str = PRIMARY_MODEL, temperature: float = 0.3) -> ChatGoogleGenerativeAI:
    _ensure_api_key(api_key)
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature,
        max_retries=2,
    )


def invoke_text_with_fallback(api_key: str, messages: list, temperature: float = 0.35) -> str:
    try:
        llm = get_llm(api_key, PRIMARY_MODEL, temperature=temperature)
        response = llm.invoke(messages)
        return str(response.content)
    except Exception:
        fallback_llm = get_llm(api_key, LITE_MODEL, temperature=temperature)
        response = fallback_llm.invoke(messages)
        return str(response.content)


def invoke_structured_with_fallback(
    api_key: str,
    schema: Type[T],
    messages: list,
    prefer_lite: bool = False,
) -> T:
    primary = LITE_MODEL if prefer_lite else PRIMARY_MODEL
    secondary = PRIMARY_MODEL if prefer_lite else LITE_MODEL
    try:
        llm = get_llm(api_key, primary, temperature=0.1)
        structured = llm.with_structured_output(schema, method="json_schema")
        return structured.invoke(messages)
    except Exception:
        llm = get_llm(api_key, secondary, temperature=0.1)
        structured = llm.with_structured_output(schema, method="json_schema")
        return structured.invoke(messages)
