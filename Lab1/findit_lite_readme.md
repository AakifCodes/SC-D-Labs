# FindIt Lite 🔍

**FindIt Lite** is a local, privacy-focused desktop application that helps you find text-based files and source code using **natural-language semantic search** instead of relying only on exact filenames. 

Everything runs locally on your machine—no cloud services required.

---

## ✨ Key Features

- **First-Time Setup Wizard:** Easily select folders and configure your search locations.
- **Natural-Language Search:** Search for files based on meaning (e.g., *"project budget notes"* or *"login function"*).
- **Multi-Format Support:** Extracts text from `PDF`, `DOCX`, `PPTX`, `XLSX`, `TXT`, `RTF`, `MD`, and source-code files.
- **Ranked Results & Preview:** View ranked matches with relevance info and preview extracted text before opening the file.
- **Folder & Index Management:** Add/remove folders and monitor indexing progress, skipped files, and errors.
- **Smart Categories & Filters:** *(Planned)* Browse files by category (Documents, Presentations, Code, etc.) and filter by metadata.
- **Search History & Recommendations:** *(Planned)* View/manage recent searches and discover similar files.

---

## 🛠️ Tech Stack

- **Frontend:** Electron (HTML, CSS, JavaScript/TypeScript)
- **Backend:** Python (local service bridge via IPC)
- **Database:** SQLite (metadata, history, and status)
- **Vector Search:** FAISS
- **Embeddings:** Sentence Transformers (`all-MiniLM-L6-v2`)

---

## 🚫 Out of Scope (v1.0)

To keep the project focused as a lightweight MVP, Version 1.0 does **not** include:
- OCR (text extraction from scanned images)
- Image, video, or audio semantic search
- Cloud synchronization
- Mobile/Web deployment or multi-user access

---

## 📁 Supported File Formats

- **Documents:** `.pdf`, `.docx`, `.rtf`
- **Presentations & Spreadsheets:** `.pptx`, `.xlsx`
- **Text & Notes:** `.txt`, `.md`
- **Code:** Common source-code files

---

## 📊 Project Status

- **Phase:** Requirements Gathering & Analysis (Version 1.0)
- **Current State:** UI prototype designed in Figma AI (HTML/CSS/JS). Backend integration with Python is in progress.

---

## 👥 Team

- **Muhammad Akif Alvi** *(Prepared Requirements Documentation)*
- **Talha**
- **Muneeb Ahmed**
- **Alif**

---

*Built as a semester project.*