import os
import re
from datetime import datetime
from config import KNOWLEDGE_DIR


class DocumentManager:
    def __init__(self, deps):
        self.deps = deps
        self.chunks = []
        self.pages = []
        self.current_page_idx = 0
        self.doc_name = ""

        # Stała Baza Wiedzy (C:\Fenotyp\knowledge)
        self.knowledge_dir = KNOWLEDGE_DIR
        self.knowledge_chunks = []  # lista krotek: (nazwa_pliku, tekst_fragmentu)
        self.knowledge_files = []
        self.refresh_knowledge_base()

    def clear(self):
        self.chunks = []
        self.pages = []
        self.current_page_idx = 0
        self.doc_name = ""

    def _clean_hyphens(self, text):
        text = text.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
        text = re.sub(r"([a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ])-\s*\n\s*([a-ząćęłńóśźż])", r"\1\2", text)
        return text

    def _extract_text_from_path(self, file_path):
        ext = os.path.splitext(file_path)[1].lower()
        text = ""

        if ext in (".txt", ".md"):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

        elif ext == ".pdf":
            if not self.deps.get("pypdf"):
                return None, "Brak biblioteki pypdf."
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = "\n\n".join(p.extract_text() or "" for p in reader.pages)

        elif ext == ".docx":
            if not self.deps.get("docx"):
                return None, "Brak biblioteki python-docx."
            import docx
            doc = docx.Document(file_path)
            text = "\n\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())

        elif ext == ".epub":
            if not self.deps.get("epub"):
                return None, "Brak bibliotek EbookLib / beautifulsoup4."
            text = self._extract_epub(file_path)

        else:
            return None, f"Nieobsługiwany format pliku: {ext}"

        clean_text = self._clean_hyphens(text).strip()
        if not clean_text:
            return None, "Dokument wydaje się pusty."
        return clean_text, None

    def load_file(self, file_path):
        clean_text, err = self._extract_text_from_path(file_path)
        if err:
            return False, err

        self.chunks = self._create_chunks(clean_text)
        self.pages = self._split_into_pages(clean_text, chars_per_page=1800)
        self.current_page_idx = 0
        self.doc_name = os.path.basename(file_path)
        return True, f"Wczytano '{self.doc_name}'. Stron: {len(self.pages)}, fragmentów RAG: {len(self.chunks)}."

    def _extract_epub(self, file_path):
        import ebooklib
        from ebooklib import epub
        from bs4 import BeautifulSoup

        book = epub.read_epub(file_path)
        blocks = []

        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            for tag in soup.find_all(["h1", "h2", "h3", "p", "li", "blockquote"]):
                raw_line = tag.get_text().replace("\u00ad", "").replace("\u200b", "")
                line = " ".join(raw_line.split())
                if not line:
                    continue
                if tag.name in ("h1", "h2", "h3"):
                    blocks.append(f"\n=== {line.upper()} ===")
                else:
                    blocks.append(f"    {line}")

        if not blocks:
            for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
                soup = BeautifulSoup(item.get_content(), "html.parser")
                raw = soup.get_text(separator="\n", strip=True).replace("\u00ad", "")
                if raw:
                    blocks.append(raw)

        return "\n\n".join(blocks)

    def _create_chunks(self, text, chunk_size=1200, overlap=200):
        chunks = []
        start = 0
        while start < len(text):
            chunks.append(text[start:start + chunk_size])
            start += (chunk_size - overlap)
        return chunks

    def _split_into_pages(self, text, chars_per_page=1800):
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        pages = []
        current_page = []
        current_len = 0

        for para in paragraphs:
            if current_len + len(para) > chars_per_page and current_page:
                pages.append("\n\n".join(current_page))
                current_page = [para]
                current_len = len(para)
            else:
                current_page.append(para)
                current_len += len(para) + 2

        if current_page:
            pages.append("\n\n".join(current_page))
        return pages

    # --- STAŁA BAZA WIEDZY (C:\Fenotyp\knowledge) ---
    def refresh_knowledge_base(self):
        os.makedirs(self.knowledge_dir, exist_ok=True)
        self.knowledge_chunks = []
        self.knowledge_files = []

        supported_exts = (".txt", ".md", ".pdf", ".docx", ".epub")
        for fname in sorted(os.listdir(self.knowledge_dir)):
            fpath = os.path.join(self.knowledge_dir, fname)
            if not os.path.isfile(fpath):
                continue
            if os.path.splitext(fname)[1].lower() not in supported_exts:
                continue

            clean_text, err = self._extract_text_from_path(fpath)
            if not err and clean_text:
                self.knowledge_files.append(fname)
                for ch in self._create_chunks(clean_text):
                    self.knowledge_chunks.append((fname, ch))

        return len(self.knowledge_files), len(self.knowledge_chunks)

    def save_to_knowledge_base(self, title, content, source_label="Notatka zewnętrzna"):
        os.makedirs(self.knowledge_dir, exist_ok=True)
        safe_title = re.sub(r'[\\/*?:"<>|]', "_", title.strip())
        if not safe_title:
            safe_title = f"wpis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if not safe_title.lower().endswith((".md", ".txt")):
            safe_title += ".md"

        file_path = os.path.join(self.knowledge_dir, safe_title)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

        formatted_doc = (
            f"# {title.strip()}\n"
            f"- **Data zapisu:** {timestamp}\n"
            f"- **Źródło:** {source_label}\n\n"
            f"---\n\n"
            f"{content.strip()}\n"
        )

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(formatted_doc)

        self.refresh_knowledge_base()
        return safe_title

    def retrieve_relevant(self, query, top_k=4):
        if not self.chunks:
            return ""
        keywords = set(re.findall(r'\w{4,}', query.lower()))
        if not keywords:
            return "\n---\n".join(
                f"[Źródło: {self.doc_name}]\n{ch}" for ch in self.chunks[:top_k]
            )
        scored = []
        for idx, chunk in enumerate(self.chunks):
            score = sum(1 for kw in keywords if kw in chunk.lower())
            scored.append((score, idx, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        return "\n---\n".join(
            f"[Źródło: {self.doc_name}]\n{item[2]}" for item in scored[:top_k]
        )

    def retrieve_from_knowledge(self, query, top_k=4):
        if not self.knowledge_chunks:
            return ""
        keywords = set(re.findall(r'\w{4,}', query.lower()))
        if not keywords:
            return ""

        scored = []
        for idx, (fname, chunk) in enumerate(self.knowledge_chunks):
            score = sum(1 for kw in keywords if kw in chunk.lower())
            if score > 0:
                scored.append((score, idx, fname, chunk))

        if not scored:
            return ""

        scored.sort(key=lambda x: x[0], reverse=True)
        return "\n---\n".join(
            f"[Źródło: Baza Wiedzy / {item[2]}]\n{item[3]}" for item in scored[:top_k]
        )
