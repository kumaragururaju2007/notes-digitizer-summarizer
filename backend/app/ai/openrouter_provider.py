import os
import json
import re
import time
import logging
import httpx
from typing import Dict, List, Any, Optional
from fastapi import HTTPException
from app.config import settings

logger = logging.getLogger("notewise.ai")

class OpenRouterProvider:
    """
    Centralized OpenRouter Free AI API Provider.
    Communicates with https://openrouter.ai/api/v1/chat/completions using environment-configured models.
    """
    ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
    DEFAULT_FALLBACK_MODELS = [
        "google/gemini-2.0-flash-exp:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "deepseek/deepseek-r1:free",
        "qwen/qwen-2.5-coder-32b-instruct:free",
        "mistralai/mistral-7b-instruct:free"
    ]

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, fallback_model: Optional[str] = None):
        self.api_key = (api_key or settings.OPENROUTER_API_KEY or os.environ.get("OPENROUTER_API_KEY", "")).strip()
        self.model = (model or settings.OPENROUTER_MODEL or os.environ.get("OPENROUTER_MODEL", "openrouter/free")).strip()
        self.fallback_model = (
            fallback_model or 
            getattr(settings, "OPENROUTER_FALLBACK_MODEL", "") or 
            os.environ.get("OPENROUTER_FALLBACK_MODEL", "google/gemini-2.0-flash-exp:free")
        ).strip()

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def _get_headers(self) -> Dict[str, str]:
        if not self.is_configured():
            raise HTTPException(status_code=400, detail="OpenRouter API key is not configured.")
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "NoteWise AI"
        }

    def _post_chat_completion(self, messages: List[Dict[str, str]], temperature: float = 0.3) -> str:
        headers = self._get_headers()
        
        # Build priority model list: primary model -> configured fallback model -> standard free fallbacks
        models_to_try = [self.model]
        if self.fallback_model and self.fallback_model not in models_to_try:
            models_to_try.append(self.fallback_model)
        for fb in self.DEFAULT_FALLBACK_MODELS:
            if fb not in models_to_try:
                models_to_try.append(fb)

        last_error_detail = None
        for current_model in models_to_try:
            payload = {
                "model": current_model,
                "messages": messages,
                "temperature": temperature
            }

            try:
                start_time = time.time()
                with httpx.Client(timeout=35.0) as client:
                    res = client.post(self.ENDPOINT, headers=headers, json=payload)
                    elapsed = time.time() - start_time
                    
                    if res.status_code == 200:
                        data = res.json()
                        choices = data.get("choices", [])
                        if choices and len(choices) > 0:
                            content = choices[0].get("message", {}).get("content", "")
                            if content and content.strip():
                                logger.info(f"[AI] Request completed using model '{current_model}' in {elapsed:.2f}s")
                                return content.strip()
                        raise HTTPException(status_code=500, detail="OpenRouter returned an empty response.")
                    
                    elif res.status_code == 401:
                        logger.error(f"[AI] OpenRouter API key authentication failed (HTTP 401)")
                        raise HTTPException(status_code=401, detail="OpenRouter API key is invalid or unauthorized.")
                    elif res.status_code == 429:
                        logger.warning(f"[AI] OpenRouter rate limit reached for model '{current_model}'")
                        raise HTTPException(status_code=429, detail="AI service rate limit reached. Please try again in a few moments.")
                    elif res.status_code in (500, 502, 503, 504):
                        last_error_detail = f"OpenRouter service temporarily unavailable (HTTP {res.status_code})."
                        logger.warning(f"[AI] Model '{current_model}' failed with HTTP {res.status_code}, trying fallback model...")
                        continue
                    else:
                        err_body = res.json().get("error", {}) if res.headers.get("content-type", "").startswith("application/json") else res.text
                        err_msg = err_body.get("message", str(err_body)) if isinstance(err_body, dict) else str(err_body)
                        last_error_detail = f"OpenRouter error ({res.status_code}): {err_msg}"
                        # If model is unavailable/not found, retry next fallback model
                        if "model" in err_msg.lower() or "not found" in err_msg.lower() or res.status_code == 404:
                            logger.warning(f"[AI] Model '{current_model}' not found or unavailable ({err_msg}). Trying fallback...")
                            continue
                        raise HTTPException(status_code=res.status_code, detail=f"AI service error: {err_msg}")

            except httpx.TimeoutException:
                logger.error("[AI] Request to OpenRouter timed out after 35s.")
                raise HTTPException(status_code=504, detail="AI service request timed out. Please try again.")
            except httpx.RequestError as e:
                logger.error(f"[AI] Network connection error to OpenRouter: {str(e)}")
                raise HTTPException(status_code=502, detail="Failed to connect to AI service. Check network connection.")

        raise HTTPException(status_code=500, detail=last_error_detail or "AI service processing failed across models.")

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.3) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return self._post_chat_completion(messages, temperature=temperature)

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.4) -> str:
        return self._post_chat_completion(messages, temperature=temperature)

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Extracts JSON object or array safely from AI response text."""
        try:
            return json.loads(text)
        except Exception:
            pass

        # Match markdown ```json ... ``` or ``` ... ```
        code_block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if code_block:
            extracted = code_block.group(1).strip()
            try:
                return json.loads(extracted)
            except Exception:
                pass

        # Match first '{' or '[' to last '}' or ']'
        json_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except Exception:
                pass

        raise ValueError("Could not extract valid JSON from response.")

    def generate_structured(
        self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2, max_retries: int = 1
    ) -> Any:
        full_system_prompt = (
            (system_prompt or "") +
            "\n\nIMPORTANT: You MUST respond ONLY with valid raw JSON. Do not include markdown ticks, introductory text, or trailing commentary."
        ).strip()

        attempt_prompt = prompt
        for attempt in range(max_retries + 1):
            response_text = self.generate_text(attempt_prompt, system_prompt=full_system_prompt, temperature=temperature)
            try:
                return self._extract_json(response_text)
            except ValueError:
                if attempt < max_retries:
                    logger.warning(f"[AI] Malformed JSON returned on attempt {attempt + 1}. Retrying with strict JSON instruction...")
                    attempt_prompt = (
                        f"{prompt}\n\n"
                        "ERROR: Your previous response could not be parsed as valid JSON. "
                        "Please regenerate the response strictly in raw JSON format matching the schema without any additional commentary."
                    )
                else:
                    logger.error("[AI] Failed to extract valid JSON after retries.")
                    raise HTTPException(
                        status_code=502,
                        detail="AI service returned an unparseable response. Please try again."
                    )
