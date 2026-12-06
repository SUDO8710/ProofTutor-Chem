import os
from typing import Any, Type, TypeVar
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI

T = TypeVar("T", bound=BaseModel)

PRIMARY_MODEL = os.environ.get("GEMINI_PRIMARY_MODEL", "gemini-3.5-flash")
LITE_MODEL = os.environ.get("GEMINI_LITE_MODEL", "gemini-3.5-flash-lite")


def _ensure_api_key(api_key: str) -> None:
    if not api_key:
        raise ValueError("Missing Gemini API key. Add GEMINI_API_KEY in Streamlit Secrets or the sidebar.")
    os.environ["GEMINI_API_KEY"] = api_key
    os.environ["GOOGLE_API_KEY"] = api_key


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                if item.strip():
                    parts.append(item.strip())
            elif isinstance(item, dict):
                if item.get("type") == "thought":
                    continue
                text_val = item.get("text")
                if isinstance(text_val, str) and text_val.strip():
                    parts.append(text_val.strip())
            else:
                if getattr(item, "type", None) == "thought":
                    continue
                text_val = getattr(item, "text", None)
                if isinstance(text_val, str) and text_val.strip():
                    parts.append(text_val.strip())
        if parts:
            return "\n".join(parts)
    return str(content).strip()


def get_llm(api_key: str, model_name: str = LITE_MODEL, temperature: float = 0.3) -> ChatGoogleGenerativeAI:
    _ensure_api_key(api_key)
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature,
        timeout=25,
        max_retries=1,
    )


def invoke_text_with_fallback(api_key: str, messages: list, temperature: float = 0.35) -> str:
    try:
        llm = get_llm(api_key, LITE_MODEL, temperature=temperature)
        response = llm.invoke(messages)
        return _extract_text(response.content)
    except Exception as primary_err:
        try:
            fallback_llm = get_llm(api_key, PRIMARY_MODEL, temperature=temperature)
            response = fallback_llm.invoke(messages)
            return _extract_text(response.content)
        except Exception as fallback_err:
            raise RuntimeError(
                f"Gemini API call failed ({LITE_MODEL}: {primary_err} | {PRIMARY_MODEL}: {fallback_err})"
            ) from fallback_err


def invoke_structured_with_fallback(
    api_key: str,
    schema: Type[T],
    messages: list,
    prefer_lite: bool = True,
) -> T:
    primary = LITE_MODEL if prefer_lite else PRIMARY_MODEL
    secondary = PRIMARY_MODEL if prefer_lite else LITE_MODEL
    try:
        llm = get_llm(api_key, primary, temperature=0.1)
        structured = llm.with_structured_output(schema, method="json_schema")
        return structured.invoke(messages)
    except Exception as primary_err:
        try:
            llm = get_llm(api_key, secondary, temperature=0.1)
            structured = llm.with_structured_output(schema, method="json_schema")
            return structured.invoke(messages)
        except Exception as fallback_err:
            raise RuntimeError(
                f"Gemini structured output failed ({primary}: {primary_err} | {secondary}: {fallback_err})"
            ) from fallback_err
