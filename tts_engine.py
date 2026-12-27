import sys
import threading
import subprocess


class TTSEngine:
    def __init__(self, tts_available, on_error_callback):
        self.tts_available = tts_available
        self.on_error = on_error_callback
        self.engine = None
        self.is_speaking = False
        self.default_lang = "pl"

    def set_language(self, lang):
        self.default_lang = "en" if lang == "en" else "pl"

    def speak(self, text, lang=None):
        target_lang = lang if lang in ("pl", "en") else self.default_lang
        threading.Thread(target=self._worker, args=(text, target_lang), daemon=True).start()

    def stop(self):
        self.is_speaking = False
        if self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass

    def _worker(self, text, lang="pl"):
        self.stop()
        self.is_speaking = True
        try:
            if self.tts_available:
                import pyttsx3
                engine = pyttsx3.init()
                self.engine = engine
                voices = engine.getProperty("voices")
                for voice in voices:
                    v_name = voice.name.lower()
                    v_id = voice.id.lower()
                    if lang == "en":
                        if "english" in v_name or "en-gb" in v_id or "en_gb" in v_id or "hazel" in v_name or "george" in v_name or "zira" in v_name:
                            engine.setProperty("voice", voice.id)
                            break
                    else:
                        if "polish" in v_name or "pl" in v_id or "paulina" in v_name:
                            engine.setProperty("voice", voice.id)
                            break
                engine.setProperty("rate", 165)
                engine.say(text)
                engine.runAndWait()
            elif sys.platform == "win32":
                safe_text = text.replace('"', ' ').replace("'", " ")
                culture = "en-GB" if lang == "en" else "pl-PL"
                ps_cmd = (
                    'Add-Type -AssemblyName System.Speech; '
                    '$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
                    f'try {{ $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::NotSet, [System.Speech.Synthesis.VoiceAge]::NotSet, 0, [System.Globalization.CultureInfo]::GetCultureInfo("{culture}")); }} catch {{}}; '
                    f'$s.Speak("{safe_text}");'
                )
                subprocess.run(["powershell", "-Command", ps_cmd], creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                msg = (
                    "System: Install pyttsx3 (pip install pyttsx3) to use TTS."
                    if lang == "en"
                    else "System: Zainstaluj pyttsx3 (pip install pyttsx3), aby używać lektora."
                )
                self.on_error(msg)
        except Exception as e:
            prefix = "System: TTS error:" if lang == "en" else "System: Błąd lektora:"
            self.on_error(f"{prefix} {e}")
        finally:
            self.is_speaking = False
