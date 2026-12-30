import json
import os
import config

SETTINGS_FILE = os.path.join(config.BASE_DIR, "settings.json")

DEFAULT_SETTINGS = {
    "user_name": "",
    "language": "en",
    "calendar_owner": "",
    "calendar_ics_url": config.CALENDAR_ICS_URL,
    "api_provider": "api kod",
    "custom_api_key": "",
    "custom_api_url": "",
    "custom_model_name": config.GEMINI_MODEL
}

def load_user_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                return {**DEFAULT_SETTINGS, **saved}
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()

def save_user_settings(new_settings):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(new_settings, f, indent=4, ensure_ascii=False)
