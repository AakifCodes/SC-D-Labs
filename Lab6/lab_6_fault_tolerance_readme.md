# CSE-301 — Lab 06: Fault Tolerance & Exception Handling

**Course:** CSE-301 Software Construction and Development (UIT University)  
**Student:** Muhammad Akif Alvi (`24sp-028-se`)  
**Date:** 2 Nov, 2026  

This repository contains the implementation of **Lab 06**, focusing on building fault-tolerant Python programs using `try`, `except`, `else`, `finally`, custom exceptions, retries, and checkpoint recovery.

## 🧩 Tasks Included

### 1. Safe Integer Input (`task1.py`)
* Safely reads non-negative integers from user input.
* Rejects strings, decimals, empty inputs, and negative numbers using a custom `NegativeNumberError`.
* Allows up to **3 retry attempts** with clear error messages.

### 2. Safe Mathematical Operations Library (`task2.py`)
* Implements **14 safe math operations** (`safe_add`, `safe_subtract`, `safe_multiply`, `safe_divide`, `safe_floor_divide`, `safe_modulo`, `safe_power`, `safe_sqrt`, `safe_nth_root`, `safe_log`, `safe_factorial`, `safe_abs`, `safe_exp`, `safe_percentage`, `safe_average`).
* Uses a `@_safe` decorator to gracefully handle:
  * Division by zero
  * Overflow / Underflow
  * Invalid operand types (`TypeError`)
  * Invalid domain operations (`ValueError`)
* Returns either the numeric result or a friendly `"Error: ..."` message.

### 3. Fault-Tolerant API Fetch (`task3.py`)
* Fetches JSON data from `https://official-joke-api.appspot.com/jokes/random`.
* Handles `Timeout`, `ConnectionError`, `HTTPError`, and `JSONDecodeError`.
* Retries **3 times** with a 1-second delay; returns `{"status": "fallback", "data": None}` if all attempts fail.

### 4. Checkpoint & Recovery System (`task4/`)
A fault-tolerant student record processor for **20 records** split into three modules:
* **`primary.py`:** Processes records and simulates random crashes (`SimulatedFailure`).
* **`recovery.py`:** Atomically saves JSON checkpoints with a `.bak` backup and restores state without data loss or duplication.
* **`main.py`:** Detects exceptions, triggers recovery, resumes from the last completed record, and prints the final summary (total processed, passed, failed, class average).

## ▶️ How to Run
```bash
python task1.py
python task2.py
python task3.py
python task4/main.py
```

## 🛠️ Requirements
* **Python 3.7+**
* **`requests`** library (required only for `task3.py`):
  ```bash
  pip install requests
  ```