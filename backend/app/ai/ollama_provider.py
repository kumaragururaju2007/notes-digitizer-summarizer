import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional
from app.config import settings

class OllamaProvider:
    """
    Local Ollama Provider for NoteWise AI Flashcards.
    Communicates exclusively with the locally running Ollama daemon over HTTP.
    Does NOT call external cloud APIs.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout_seconds: Optional[int] = None
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model_name = model_name or settings.OLLAMA_FLASHCARD_MODEL
        self.timeout = timeout_seconds or settings.OLLAMA_TIMEOUT_SECONDS

    def check_health(self) -> Dict[str, Any]:
        """
        Checks if Ollama is running locally and whether the configured model is installed.
        Returns:
            {
                "available": bool,
                "model": str,
                "installed_models": List[str],
                "message": str
            }
        """
        tags_url = f"{self.base_url}/api/tags"
        try:
            req = urllib.request.Request(tags_url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name", "") for m in data.get("models", [])]
                    
                    # Check if model exists (exact match or prefix without :latest)
                    model_found = False
                    configured = self.model_name.strip().lower()
                    
                    for m in models:
                        m_clean = m.lower()
                        if m_clean == configured or m_clean == f"{configured}:latest" or m_clean.startswith(f"{configured}:"):
                            model_found = True
                            break

                    if not model_found and ":" in configured:
                        # Check base name without tag
                        base_configured = configured.split(":")[0]
                        for m in models:
                            if m.lower().startswith(base_configured):
                                model_found = True
                                break

                    if not models:
                        return {
                            "available": False,
                            "model": self.model_name,
                            "installed_models": [],
                            "message": "Ollama is running, but no local models are installed."
                        }

                    if not model_found:
                        return {
                            "available": False,
                            "model": self.model_name,
                            "installed_models": models,
                            "message": f"Flashcard model '{self.model_name}' is not installed in local Ollama."
                        }

                    return {
                        "available": True,
                        "model": self.model_name,
                        "installed_models": models,
                        "message": "Ollama is ready"
                    }
                else:
                    return {
                        "available": False,
                        "model": self.model_name,
                        "installed_models": [],
                        "message": f"Ollama returned HTTP status {resp.status}"
                    }

        except urllib.error.URLError as e:
            return {
                "available": False,
                "model": self.model_name,
                "installed_models": [],
                "message": "Ollama is not running"
            }
        except Exception as e:
            return {
                "available": False,
                "model": self.model_name,
                "installed_models": [],
                "message": f"Ollama health check error: {str(e)}"
            }

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2
    ) -> Dict[str, Any]:
        """
        Sends a request to local Ollama with JSON format enforcement.
        Returns:
            {
                "success": bool,
                "raw_response": str,
                "data": dict | None,
                "error": str | None
            }
        """
        # First verify health
        health = self.check_health()
        if not health["available"]:
            return {
                "success": False,
                "raw_response": "",
                "data": None,
                "error": health["message"]
            }

        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": temperature
            }
        }
        if system_prompt:
            payload["system"] = system_prompt

        json_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=json_bytes,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    resp_body = json.loads(resp.read().decode("utf-8"))
                    raw_text = resp_body.get("response", "").strip()
                    
                    # Try parsing JSON
                    try:
                        parsed = json.loads(raw_text)
                        return {
                            "success": True,
                            "raw_response": raw_text,
                            "data": parsed,
                            "error": None
                        }
                    except json.JSONDecodeError as json_err:
                        return {
                            "success": False,
                            "raw_response": raw_text,
                            "data": None,
                            "error": f"Failed to parse JSON response from Ollama: {str(json_err)}"
                        }
                else:
                    return {
                        "success": False,
                        "raw_response": "",
                        "data": None,
                        "error": f"Ollama HTTP error {resp.status}"
                    }

        except urllib.error.URLError as e:
            if "timed out" in str(e).lower() or isinstance(e.reason, TimeoutError):
                return {
                    "success": False,
                    "raw_response": "",
                    "data": None,
                    "error": "Flashcard generation is taking longer than expected. Please try again or select fewer cards."
                }
            return {
                "success": False,
                "raw_response": "",
                "data": None,
                "error": f"Cannot connect to local Ollama daemon at {self.base_url}: {str(e.reason)}"
            }
        except Exception as e:
            return {
                "success": False,
                "raw_response": "",
                "data": None,
                "error": f"Ollama generation error: {str(e)}"
            }
