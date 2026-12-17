import json
import re
import urllib.error
import urllib.parse
import urllib.request

from wisper.shared.free_models.call_with_fallback import call_with_fallback
from wisper.shared.http.open_api import open_api


def _request_json(config, key, instructions, payload):
    base = config.summary_base_url.rstrip("/")
    endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key

    def post(model):
        request_body = {"model": model, "temperature": 0,
                        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": payload}]}
        if urllib.parse.urlsplit(base).hostname in ("localhost", "127.0.0.1", "::1"):
            # Local models (Ollama's qwen3.5) think by default: about 7x slower for minutes that need no reasoning.
            request_body["reasoning_effort"] = "none"
        request = urllib.request.Request(endpoint, data=json.dumps(request_body).encode("utf-8"), headers=headers, method="POST")
        with open_api(request, config.summary_timeout) as response:
            raw = response.read(2 * 1024**2 + 1)
        if len(raw) > 2 * 1024**2:
            raise ValueError("Réponse API trop volumineuse")
        return json.loads(raw)

    try:
        # A free OpenRouter model that is gone or busy gives way to another free one.
        result, _model = call_with_fallback(base, config.summary_model, post)
        content = result["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("L’API n’a pas retourné un compte rendu JSON valide.")
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
        result = json.loads(content)
        if not isinstance(result, dict):
            raise ValueError("L’API n’a pas retourné un compte rendu JSON valide.")
        return result
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"API : erreur HTTP {exc.code}. Vérifier URL, accès, quota et modèle.") from None
    except urllib.error.URLError:
        raise RuntimeError("API injoignable. Vérifier connexion, proxy et certificat de l’entreprise.") from None
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise ValueError("L’API n’a pas retourné un compte rendu JSON valide.") from None
