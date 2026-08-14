import json
import re
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from fastapi import HTTPException
import httpx

from app.config import settings

# In-memory translation session cache: "source|target|text" -> translated_text
_translation_cache: Dict[str, str] = {}

# Configurable Supported Languages Mapping
SUPPORTED_LANGUAGES: List[Dict[str, str]] = [
    {"code": "auto", "name": "Auto Detect"},
    {"code": "en", "name": "English"},
    {"code": "ta", "name": "Tamil"},
    {"code": "hi", "name": "Hindi"},
    {"code": "te", "name": "Telugu"},
    {"code": "kn", "name": "Kannada"},
    {"code": "ml", "name": "Malayalam"},
    {"code": "es", "name": "Spanish"},
    {"code": "fr", "name": "French"},
    {"code": "de", "name": "German"},
    {"code": "ja", "name": "Japanese"},
    {"code": "zh", "name": "Chinese"},
    {"code": "it", "name": "Italian"},
    {"code": "ru", "name": "Russian"},
    {"code": "pt", "name": "Portuguese"},
    {"code": "ar", "name": "Arabic"}
]

# Language resolution mapping
LANG_MAP: Dict[str, str] = {
    "auto": "Auto Detect",
    "autodetect": "Auto Detect",
    "auto detect": "Auto Detect",
    "en": "English",
    "english": "English",
    "ta": "Tamil",
    "tamil": "Tamil",
    "hi": "Hindi",
    "hindi": "Hindi",
    "te": "Telugu",
    "telugu": "Telugu",
    "kn": "Kannada",
    "kannada": "Kannada",
    "ml": "Malayalam",
    "malayalam": "Malayalam",
    "es": "Spanish",
    "spanish": "Spanish",
    "fr": "French",
    "french": "French",
    "de": "German",
    "german": "German",
    "ja": "Japanese",
    "japanese": "Japanese",
    "zh": "Chinese",
    "chinese": "Chinese",
    "it": "Italian",
    "italian": "Italian",
    "ru": "Russian",
    "russian": "Russian",
    "pt": "Portuguese",
    "portuguese": "Portuguese",
    "ar": "Arabic",
    "arabic": "Arabic"
}

class TranslationService:
    """
    Hugging Face Inference Providers Translation Engine.
    Powered by Qwen/Qwen2.5-72B-Instruct via router.huggingface.co/v1 with OpenAI-compatible protocol.
    """

    @staticmethod
    def check_health() -> Dict[str, Any]:
        """
        Checks availability of Hugging Face Inference Providers.
        """
        if settings.HF_TOKEN and settings.HF_TOKEN.strip():
            return {
                "available": True,
                "service": "Hugging Face Inference Providers",
                "model": settings.HF_TRANSLATION_MODEL or "Qwen/Qwen2.5-72B-Instruct"
            }
        return {
            "available": False,
            "service": "Hugging Face Inference Providers",
            "message": "Hugging Face API Token (HF_TOKEN) is not configured."
        }

    @staticmethod
    def get_supported_languages() -> List[Dict[str, str]]:
        """
        Returns supported language mapping list.
        """
        return SUPPORTED_LANGUAGES

    @classmethod
    def translate_text(cls, text: str, source_language: str = "auto", target_language: str = "ta") -> Dict[str, Any]:
        """
        Translates selected word or sentence using Hugging Face Inference Providers.
        """
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            raise HTTPException(status_code=400, detail="Please select some text to translate.")

        token = settings.HF_TOKEN
        if not token or not token.strip():
            raise HTTPException(
                status_code=503,
                detail="Translation service is temporarily unavailable (HF_TOKEN not set)."
            )

        src_raw = (source_language or "auto").strip().lower()
        tgt_raw = (target_language or "ta").strip().lower()

        src_name = LANG_MAP.get(src_raw, source_language)
        tgt_name = LANG_MAP.get(tgt_raw, target_language)

        # Validate identical source and target languages
        if src_name != "Auto Detect" and src_name.lower() == tgt_name.lower():
            raise HTTPException(status_code=400, detail="Source and target languages are the same.")

        # Check in-memory session cache
        cache_key = f"{src_name.lower()}|{tgt_name.lower()}|{cleaned_text}"
        if cache_key in _translation_cache:
            return {
                "translated_text": _translation_cache[cache_key],
                "source": source_language,
                "target": target_language,
                "cached": True
            }

        url = "https://router.huggingface.co/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {token.strip()}",
            "Content-Type": "application/json"
        }

        system_prompt = (
            "You are NoteWise AI Language Translation Engine powered by Hugging Face. "
            "Your task is to accurately translate text into the requested target language. "
            "Rules:\n"
            "1. Return ONLY the final translated text.\n"
            "2. Do NOT include markdown code blocks, quotes, introductory text, or explanations.\n"
            "3. Preserve academic terms, proper nouns, and equations accurately."
        )

        user_prompt = f"Translate the following text from {src_name} to {tgt_name}:\n{cleaned_text}"

        model_name = settings.HF_TRANSLATION_MODEL or settings.HF_SUMMARY_MODEL or "Qwen/Qwen2.5-72B-Instruct"

        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 1200
        }

        try:
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    # Clean markdown blocks if present
                    if content.startswith("```"):
                        content = re.sub(r"^```(?:[a-zA-Z]+)?\s*", "", content)
                        content = re.sub(r"\s*```$", "", content)

                    content = content.strip().strip('"').strip("'")

                    if not content:
                        raise HTTPException(
                            status_code=400,
                            detail="No translation was returned. Try selecting a larger phrase."
                        )

                    # Update in-memory cache
                    _translation_cache[cache_key] = content

                    return {
                        "translated_text": content,
                        "source": source_language,
                        "target": target_language,
                        "cached": False
                    }
                else:
                    raise HTTPException(
                        status_code=503,
                        detail="Translation service is temporarily unavailable."
                    )

        except HTTPException:
            raise
        except Exception as e:
            print(f"[HF Translation] Error calling Hugging Face Inference API: {e}")
            raise HTTPException(
                status_code=503,
                detail="Translation service is temporarily unavailable."
            )
