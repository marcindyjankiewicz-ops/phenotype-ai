import os
import json
from datetime import datetime
from config import HISTORY_DIR, SYSTEM_PROMPT

class SessionStorage:
    def __init__(self):
        os.makedirs(HISTORY_DIR, exist_ok=True)
        self.current_file = None
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def start_new(self):
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.current_file = os.path.join(HISTORY_DIR, f"sesja_{timestamp}.json")
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.save()

    def save(self):
        if not self.current_file:
            return
        try:
            with open(self.current_file, "w", encoding="utf-8") as f:
                json.dump(self.messages, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Błąd zapisu sesji: {e}")

    def list_sessions(self):
        files = sorted(
            [f for f in os.listdir(HISTORY_DIR) if f.endswith(".json")],
            reverse=True
        )
        return [f.replace(".json", "") for f in files]

    def load(self, session_name):
        full_path = os.path.join(HISTORY_DIR, f"{session_name}.json")
        with open(full_path, "r", encoding="utf-8") as f:
            self.messages = json.load(f)
        self.current_file = full_path
        return self.messages
