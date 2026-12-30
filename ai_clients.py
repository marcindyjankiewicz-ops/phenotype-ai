import json
import urllib.request
import urllib.error
from config import OLLAMA_URL, OLLAMA_MODEL_11B, SYSTEM_PROMPT_PL, SYSTEM_PROMPT_EN
from settings_manager import load_user_settings

def get_dynamic_system_prompt(base_prompt=None):
    settings = load_user_settings()
    if not base_prompt:
        base_prompt = SYSTEM_PROMPT_EN if settings.get("language") == "en" else SYSTEM_PROMPT_PL
    user_title = settings.get("user_name", "User").strip() or "User"
    if settings.get("language") == "en":
        return (
            f"{base_prompt}\n"
            f"The current user is addressed as: {user_title}. "
            f"Address them directly in British English using this title/name (e.g. {user_title})."
        )
    return (
        f"{base_prompt}\n"
        f"Aktualny rozmówca przedstawia się jako: {user_title}. "
        f"Zwracaj się do tej osoby bezpośrednio w tej formie (np. {user_title})."
    )

def query_ollama(messages_history, model_name=OLLAMA_MODEL_11B):
    updated_history = []
    has_system = False
    for msg in messages_history:
        if msg.get("role") == "system":
            updated_history.append({"role": "system", "content": get_dynamic_system_prompt(msg.get("content"))})
            has_system = True
        else:
            updated_history.append(msg)

    if not has_system:
        updated_history.insert(0, {"role": "system", "content": get_dynamic_system_prompt()})


    data = json.dumps({
        "model": model_name,
        "messages": updated_history,
        "stream": False,
        "options": {"temperature": 0.2}
    }).encode("utf-8")

    req = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("message", {}).get("content", "Błąd odpowiedzi.")
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Błąd HTTP Ollamy ({e.code}) dla modelu '{model_name}': {error_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Brak połączenia z serwerem Ollamy pod adresem {OLLAMA_URL}: {e.reason}") from e


def query_cloud_api(full_prompt, img_b64=None, img_mime="image/jpeg"):
    settings = load_user_settings()
    api_key = settings.get("custom_api_key", "").strip()
    api_url = settings.get("custom_api_url", "").strip()
    model_name = settings.get("custom_model_name", "").strip()

    if not api_key or "WSTAW_TUTAJ" in api_key:
        raise RuntimeError("Brak własnego klucza API. Wpisz swój klucz w oknie Ustawień (⚙️).")

    if not api_url:
        api_url = "https://googleapis.com"
    if not model_name:
        model_name = "gemini-2.0-flash"

    user_content = [{"type": "text", "text": full_prompt}]
    if img_b64:
        user_content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{img_mime};base64,{img_b64}"}
        })

    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": get_dynamic_system_prompt()},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.2
    }

    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    req = urllib.request.Request(api_url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Błąd HTTP API ({e.code}): {error_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Brak połączenia z serwerem API: {e.reason}") from e


query_gemini = query_cloud_api


def ensure_ollama_model(model_name):
    url = OLLAMA_URL.replace("/api/chat", "/api/pull")
    data = json.dumps({"name": model_name, "stream": False}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            return res_data.get("status") == "success"
    except Exception as e:
        raise RuntimeError(f"Nie udało się pobrać modelu '{model_name}': {e}") from e
