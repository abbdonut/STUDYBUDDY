import json
import re

from flask import current_app
from groq import Groq


class AIServiceError(Exception):
    """User-friendly AI service failure."""


def _client():
    api_key = current_app.config.get("GROQ_API_KEY")
    if not api_key:
        raise AIServiceError(
            "Groq is not configured yet. Add GROQ_API_KEY to your .env file and restart the app."
        )
    return Groq(api_key=api_key)


def _model():
    return current_app.config.get("GROQ_MODEL", "openai/gpt-oss-120b")


def _extract_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise AIServiceError("The AI returned an unreadable response. Please try again.")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise AIServiceError("The AI returned invalid JSON. Please try again.") from exc


def chat(messages, max_tokens=1100):
    """Send a conversational request to Groq."""
    try:
        response = _client().chat.completions.create(
            model=_model(),
            messages=messages,
            temperature=0.6,
            max_tokens=max_tokens,
        )
        content = response.choices[0].message.content
        return content.strip() if content else "I could not generate a response."
    except AIServiceError:
        raise
    except Exception as exc:
        raise AIServiceError(_friendly_groq_error(exc)) from exc


def _create_completion(messages, max_tokens, temperature, json_mode=False):
    kwargs = {
        "model": _model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    return _client().chat.completions.create(**kwargs)


def generate_json(prompt, max_tokens=3500):
    """Ask Groq for a JSON-only response and return the parsed object."""
    messages = [
        {
            "role": "system",
            "content": "You are a precise JSON generator. Return only valid JSON with no markdown or commentary.",
        },
        {"role": "user", "content": prompt},
    ]

    try:
        response = _create_completion(messages, max_tokens, 0.4, json_mode=True)
    except AIServiceError:
        raise
    except Exception as exc:
        error_text = str(exc).lower()
        json_mode_supported = any(
            token in error_text for token in ("response_format", "json_object", "json mode")
        )
        if not json_mode_supported:
            raise AIServiceError(_friendly_groq_error(exc)) from exc
        try:
            response = _create_completion(messages, max_tokens, 0.4, json_mode=False)
        except AIServiceError:
            raise
        except Exception as retry_exc:
            raise AIServiceError(_friendly_groq_error(retry_exc)) from retry_exc

    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise AIServiceError("The AI returned an unreadable response. Please try again.") from exc
    if not content:
        raise AIServiceError("The AI returned an empty response.")
    return _extract_json(content)


def generate_quiz_questions(document_text, question_count, difficulty):
    prompt = f"""
Create exactly {question_count} multiple-choice questions for a university student.

Difficulty: {difficulty}
Document excerpt:
{document_text}

Return JSON in this exact shape:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": 0,
      "explanation": "Short explanation of why the correct answer is right"
    }}
  ]
}}

Rules:
- Base every question on the supplied document, not general knowledge.
- Each question must have exactly four distinct options.
- correct_answer must be an integer from 0 to 3.
- Keep explanations under 45 words.
- Return only the JSON object.
"""
    data = generate_json(prompt, max_tokens=4500)
    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, list):
        raise AIServiceError("The AI did not return a valid quiz. Please try again.")

    cleaned = []
    for index, item in enumerate(questions[:question_count], start=1):
        if not isinstance(item, dict):
            continue
        options = item.get("options")
        correct = item.get("correct_answer")
        question = str(item.get("question", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        if (
            not question
            or not isinstance(options, list)
            or len(options) != 4
            or not all(str(option).strip() for option in options)
            or not isinstance(correct, int)
            or not 0 <= correct <= 3
        ):
            continue
        cleaned.append(
            {
                "question": question,
                "options": [str(option).strip() for option in options],
                "correct_answer": correct,
                "explanation": explanation,
            }
        )

    if not cleaned:
        raise AIServiceError("The AI could not generate usable questions from this PDF.")
    return cleaned


def _friendly_groq_error(exc):
    message = str(exc).lower()
    if "api key" in message or "unauthorized" in message or "401" in message:
        return "Groq rejected the API key. Check GROQ_API_KEY in your .env file."
    if "rate limit" in message or "rate_limit" in message or "429" in message or "tokens per minute" in message or "413" in message:
        return "The AI request was too large for Groq's current limit. Try fewer questions or a shorter PDF."
    if "model" in message and ("not found" in message or "does not exist" in message):
        return "The configured Groq model is unavailable. Check GROQ_MODEL in your .env file."
    return "The AI service is unavailable right now. Please try again."
