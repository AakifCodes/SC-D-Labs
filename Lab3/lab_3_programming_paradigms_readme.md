# CSE-301 — Lab 03: Procedural & Object-Oriented Programming

**Course:** CSE-301 Software Construction and Development (UIT University)  
**Student:** Muhammad Akif Alvi (`24SP-028-SE`)  
**Date:** 05 Oct 2026  

This repository contains the implementation of **Lab 03**, covering Procedural Programming (character-level parsing) and Object-Oriented Programming (OOP) in Python.

---

## 🧩 Task 1: Markdown Header Parser (`T1.py`)

A character-level state machine that converts Markdown headers into ASCII-formatted headers **without** using regex, `split()`, or `.startswith()`.

### Rules
* `# Header` → `HEADER` (uppercase) with `=` underline
* `## Header` → `Header` (normal case) with `-` underline
* `###+ Header` → Left unchanged
* All non-header text is preserved exactly as is.

### How to Run
```bash
python T1.py
```

---

## 🏥 Task 2: Hospital Resource Allocation Agent

An OOP-based Python system that loads hospital datasets from CSV files, ranks patients by priority, checks doctor/resource constraints, and generates optimal allocation recommendations.

### Project Structure
```text
Hospital_Resource_Allocation_Agent_LLM_Lab/
├── dataset/
│   ├── doctors.csv        # Doctor profiles, specialties & workloads
│   ├── patients.csv       # Patient details, urgency & waiting times
│   └── resources.csv      # Hospital beds, ICU & ER availability
└── src/
    ├── main.py                # Entry point
    ├── models.py              # Dataclasses (Patient, Doctor, Resource, Allocation)
    ├── data_loader.py         # CSV dataset loader
    ├── priority_service.py    # Patient priority scoring & ranking
    ├── constraint_engine.py   # Eligibility & feasibility checks
    ├── allocation_agent.py    # Core allocation logic
    └── search_engine.py       # UCS & A* search algorithms
```

### How to Run
```bash
python src/main.py
```

---

## 🛠️ Requirements
* **Python 3.7+**
* No external libraries required (uses standard library only: `csv`, `dataclasses`, `heapq`, `pathlib`, `typing`).