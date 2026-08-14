import os
import json
import base64
import urllib.request
import urllib.error
import logging
from typing import Optional
from app.config import settings

logger = logging.getLogger("notewise.ai")

VISION_SYSTEM_PROMPT = """You are an exact document transcription system.

Transcribe ONLY the text that is visibly present in the provided handwritten academic document.

Requirements:
1. Preserve headings.
2. Preserve paragraphs.
3. Preserve numbered lists.
4. Preserve bullet points.
5. Preserve equations.
6. Preserve chemical formulas.
7. Preserve mathematical symbols.
8. Preserve line structure where meaningful.
9. Do not invent missing words.
10. Do not summarize.
11. Do not explain.
12. Do not add information from your own knowledge.
13. If a word genuinely cannot be read, write [UNCLEAR].
14. Do not insert spaces inside correctly written words.
15. Preserve scientific notation.

Return ONLY the transcription."""

class OpenRouterVisionProvider:
    """
    OpenRouter Vision AI OCR Provider.
    Invoked as a direct image vision OCR when local OCR (RapidOCR/Tesseract) yields low confidence or corrupted handwriting.
    """
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.OPENROUTER_API_KEY
        self.model = model or settings.OPENROUTER_MODEL or "google/gemini-2.0-flash-exp:free"

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def encode_image_to_base64(self, image_path: str) -> str:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    def transcribe_image(self, image_path: str) -> Optional[str]:
        if not self.is_configured() or not os.path.exists(image_path):
            logger.warning("[Vision OCR] OpenRouter API key missing or image path not found.")
            return None

        try:
            b64_image = self.encode_image_to_base64(image_path)
            
            ext = os.path.splitext(image_path)[1].lower()
            mime_type = "image/png"
            if ext in (".jpg", ".jpeg"):
                mime_type = "image/jpeg"
            elif ext == ".webp":
                mime_type = "image/webp"

            data_url = f"data:{mime_type};base64,{b64_image}"

            headers = {
                "Authorization": f"Bearer {self.api_key.strip()}",
                "HTTP-Referer": "https://notewise.ai",
                "X-Title": "NoteWise AI Vision OCR",
                "Content-Type": "application/json"
            }

            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": VISION_SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Transcribe exact text from this handwritten academic document image according to instructions."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": data_url
                                }
                            }
                        ]
                    }
                ],
                "temperature": 0.0
            }

            url = "https://openrouter.ai/api/v1/chat/completions"
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

            with urllib.request.urlopen(req, timeout=35) as resp:
                if resp.status == 200:
                    res_body = resp.read().decode("utf-8")
                    res_data = json.loads(res_body)
                    choices = res_data.get("choices", [])
                    if choices and len(choices) > 0:
                        transcription = choices[0].get("message", {}).get("content", "").strip()
                        logger.info(f"[Vision OCR] OpenRouter Vision model successfully transcribed image {os.path.basename(image_path)}.")
                        return transcription

            return None
        except Exception as e:
            logger.error(f"[Vision OCR] Error during vision transcription: {e}")
            return None
