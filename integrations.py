import io
import base64
from datetime import datetime, timedelta, date, timezone
from settings_manager import load_user_settings


def process_pil_image(img):
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((1280, 1280))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return base64.b64encode(buffer.getvalue()).decode("utf-8"), "image/jpeg"


def search_web_ddg(query, max_results=5, lang="pl"):
    if not query or not query.strip():
        return "No search query provided." if lang == "en" else "Brak zapytania do wyszukiwarki."

    DDGS = None
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            return (
                "DuckDuckGo library missing. Install via: pip install ddgs"
                if lang == "en"
                else "Brak biblioteki DuckDuckGo. Zainstaluj ją komendą: pip install ddgs"
            )

    region = "uk-en" if lang == "en" else "pl-pl"

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, region=region, safesearch="moderate", max_results=max_results))

        if not results:
            return (
                f"No DuckDuckGo results found for query: '{query}'."
                if lang == "en"
                else f"Brak wyników w DuckDuckGo dla zapytania: '{query}'."
            )

        if lang == "en":
            formatted = f"LIVE WEB SEARCH RESULTS (DuckDuckGo UK/EN) FOR '{query}':\n"
            for i, item in enumerate(results, 1):
                title = item.get("title", "No title")
                body = item.get("body", "")
                href = item.get("href", "")
                formatted += f"{i}. {title}\n   Summary: {body}\n   Source: {href}\n"
        else:
            formatted = f"AKTUALNE WYNIKI Z INTERNETU (DuckDuckGo) DLA '{query}':\n"
            for i, item in enumerate(results, 1):
                title = item.get("title", "Brak tytułu")
                body = item.get("body", "")
                href = item.get("href", "")
                formatted += f"{i}. {title}\n   Opis: {body}\n   Źródło: {href}\n"
        return formatted
    except Exception as e:
        return f"DuckDuckGo search error: {e}" if lang == "en" else f"Błąd wyszukiwarki DuckDuckGo: {e}"


def _format_event_start(dt_val, lang="pl"):
    if isinstance(dt_val, datetime):
        if dt_val.tzinfo is not None:
            dt_val = dt_val.astimezone()
        return dt_val.strftime("%Y-%m-%d %H:%M")
    if isinstance(dt_val, date):
        all_day = "all day" if lang == "en" else "cały dzień"
        return f"{dt_val.strftime('%Y-%m-%d')} ({all_day})"
    return str(dt_val)


def _event_sort_key(dt_val):
    if isinstance(dt_val, datetime):
        if dt_val.tzinfo is None:
            return dt_val.replace(tzinfo=timezone.utc)
        return dt_val.astimezone(timezone.utc)
    if isinstance(dt_val, date):
        return datetime(dt_val.year, dt_val.month, dt_val.day, tzinfo=timezone.utc)
    return datetime.max.replace(tzinfo=timezone.utc)


def get_calendar_events(calendar_available=True, lang="pl", days_ahead=7):
    try:
        import requests
        import icalendar
        import recurring_ical_events
    except ImportError:
        return (
            "Missing iCal libraries. Install via: pip install icalendar recurring-ical-events requests"
            if lang == "en"
            else "Brak bibliotek iCal. Zainstaluj je komendą: pip install icalendar recurring-ical-events requests"
        )

    settings = load_user_settings()
    ics_url = (settings.get("calendar_ics_url") or "").strip()
    cal_owner = (settings.get("calendar_owner") or "Domyślny").strip()

    if not ics_url or "WSTAW_TUTAJ" in ics_url or not ics_url.startswith("http"):
        return (
            "Private iCal link not configured. Open Settings (⚙️) to paste your secret Google Calendar .ics URL."
            if lang == "en"
            else "Brak skonfigurowanego linku iCal. Otwórz Ustawienia (⚙️), aby wkleić swój tajny link .ics z Kalendarza Google."
        )

    try:
        resp = requests.get(ics_url, timeout=15)
        resp.raise_for_status()
        cal = icalendar.Calendar.from_ical(resp.content)

        now_utc = datetime.now(timezone.utc)
        end_utc = now_utc + timedelta(days=days_ahead)
        events = recurring_ical_events.of(cal).between(now_utc, end_utc)

        if not events:
            return (
                f"No upcoming calendar events in the next {days_ahead} days ({cal_owner})."
                if lang == "en"
                else f"Brak nadchodzących wydarzeń w kalendarzu [{cal_owner}] w ciągu najbliższych {days_ahead} dni."
            )

        events_sorted = sorted(events, key=lambda ev: _event_sort_key(ev.get("DTSTART").dt))
        header = (
            f"UPCOMING CALENDAR EVENTS [{cal_owner}] (NEXT {days_ahead} DAYS):\n"
            if lang == "en"
            else f"NADCHODZĄCE WYDARZENIA Z KALENDARZA [{cal_owner}] (NAJBLIŻSZE {days_ahead} DNI):\n"
        )
        lines = [header]
        for ev in events_sorted[:15]:
            dt_raw = ev.get("DTSTART").dt
            when_str = _format_event_start(dt_raw, lang=lang)
            default_title = "Untitled" if lang == "en" else "Bez tytułu"
            summary = str(ev.get("SUMMARY", default_title))
            location = str(ev.get("LOCATION", "")).strip()
            loc_suffix = f" [{location}]" if location else ""
            lines.append(f"- {when_str}: {summary}{loc_suffix}")

        return "\n".join(lines)
    except Exception as e:
        return (
            f"Error reading private iCal calendar: {e}"
            if lang == "en"
            else f"Błąd odczytu prywatnego kalendarza iCal: {e}"
        )
