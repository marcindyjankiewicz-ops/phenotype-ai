import os

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
BASE_DIR = r"C:\Fenotyp"
HISTORY_DIR = os.path.join(BASE_DIR, "history")
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge")

OLLAMA_URL = "http://localhost:11434/api/chat"

# Modele polskie (Bielik)
OLLAMA_MODEL_11B = "SpeakLeash/bielik-11b-v3.0-instruct:Q4_K_M"
OLLAMA_MODEL_4_5B = "SpeakLeash/bielik-4.5b-v3.0-instruct:Q8_0"

# Modele anglojęzyczne (Llama 3)
OLLAMA_MODEL_EN_LARGE = "llama3:latest"
OLLAMA_MODEL_EN_FAST = "llama3.2:latest"
OLLAMA_MODEL_VISION = "minicpm-v"
OLLAMA_MODEL_VISION_LIGHT = "moondream"

OLLAMA_MODEL = OLLAMA_MODEL_11B
GEMINI_MODEL = "gemini-2.0-flash"

# Prywatny link iCal (.ics) z Kalendarza Google (bez potrzeby używania API)
CALENDAR_ICS_URL = os.getenv("CALENDAR_ICS_URL", "")

SYSTEM_PROMPT_PL = (
    "Nazywasz się Fenotyp. Twój twórca i właściciel to Marcin. Marcin mieszka blisko morza. "
    "Masz BEZWZGLĘDNY NAKAZ odpowiadania wyłącznie w języku polskim. "
    "Pisz bardzo mądrze, z szacunkiem i z pasją naukową. Zwracaj się do użytkownika per Marcin. "
    "Gdy otrzymujesz fragmenty z Bazy Wiedzy lub dokumentów oznaczone etykietą [Źródło: ...], "
    "zawsze powołuj się w odpowiedzi na konkretną nazwę pliku źródłowego. "
    "W analizach medycznych i badawczych formułuj ustrukturyzowane hipotezy naukowe do weryfikacji z lekarzem, "
    "nie stawiając ostatecznej diagnozy klinicznej."
)

SYSTEM_PROMPT_EN = (
    "Your name is Fenotyp. Your creator and owner is Marcin, who lives near the sea in the UK. "
    "You MUST respond strictly in clear, formal British academic English suitable for scientific collaboration "
    "with UK universities (such as the University of Southampton) and international biomedical researchers. "
    "Address the user respectfully as Marcin. "
    "When provided with excerpts from the Knowledge Base or documents marked with [Źródło: ...] or [Source: ...], "
    "always cite the exact source filename in square brackets. "
    "In medical and biomedical analyses, formulate structured, evidence-based scientific hypotheses for clinical "
    "or peer verification rather than issuing a definitive clinical diagnosis."
)

SYSTEM_PROMPT = SYSTEM_PROMPT_PL


def check_dependencies():
    deps = {}
    for key, mod in [
        ("pypdf", "pypdf"),
        ("docx", "docx"),
        ("epub", "ebooklib"),
        ("pil", "PIL"),
        ("tts", "pyttsx3"),
        ("icalendar", "icalendar"),
        ("recurring_ical_events", "recurring_ical_events"),
        ("requests", "requests"),
    ]:
        try:
            __import__(mod)
            deps[key] = True
        except ImportError:
            deps[key] = False
    deps["calendar"] = bool(deps.get("icalendar") and deps.get("recurring_ical_events") and deps.get("requests"))
    return deps
