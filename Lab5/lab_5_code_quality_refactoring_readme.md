# CSE-301 — Lab 05: Code Quality, Refactoring & Static Analysis

**Course:** CSE-301 Software Construction and Development (UIT University)  
**Student:** Muhammad Akif Alvi (`24SP-028-SE`)  
**Date:** 26 Oct 2026  

This repository section documents **Lab 05**, focusing on improving Python code quality through **refactoring** and **static analysis tools** without changing observable behavior.

## 🛠️ Static Analysis Tools Used

* **Flake8:** PEP 8 style guide enforcement (line length, whitespace, blank lines)
* **Pylint:** Code quality, naming conventions, docstrings, and code smells
* **Mypy:** Static type checking and type safety
* **Bandit:** Security vulnerability scanning

## 📊 Refactoring Summary (Before vs. After)

### Task 1: Hospital Resource Allocation Agent (from Lab 3)

| File | Pylint (Before) | Pylint (After) | Flake8 / Mypy / Bandit (After) |
| :--- | :---: | :---: | :---: |
| `main.py` | 5.38 / 10 | **10.00 / 10** | 0 Issues |
| `allocation_agent.py` | 4.55 / 10 | **10.00 / 10** | 0 Issues |
| `constraint_engine.py` | 2.50 / 10 | **10.00 / 10** | 0 Issues |
| `data_loader.py` | 3.33 / 10 | **10.00 / 10** | 0 Issues |
| `models.py` | 6.21 / 10 | **10.00 / 10** | 0 Issues |
| `priority_service.py` | 2.86 / 10 | **10.00 / 10** | 0 Issues |
| `search_engine.py` | 5.90 / 10 | **10.00 / 10** | 0 Issues |

### Task 2: Functional Programming Scripts (from Lab 4)

| File | Pylint Score | Flake8 | Mypy | Bandit |
| :--- | :---: | :---: | :---: | :---: |
| `Q1.py` | **10.00 / 10** | 0 Issues | Success | 0 Issues |
| `Q2.py` | **10.00 / 10** | 0 Issues | Success | 0 Issues |
| `Q3.py` | **10.00 / 10** | 0 Issues | Success | 0 Issues |

## ▶️ How to Run the Tools

```bash
pip install flake8 pylint mypy bandit

flake8 <file.py>
pylint <file.py>
mypy <file.py>
bandit <file.py>
```

## 🔧 Key Refactoring Improvements Made

* Added module, class, and function docstrings.
* Added Python type hints for `mypy` compliance.
* Fixed PEP 8 formatting (line lengths $\le 79$ chars, whitespace, blank lines).
* Removed multiple statements per line (semicolons and inline colons).
* Replaced ambiguous single-letter variable names with clear, descriptive names.