# CSE-301 — Lab 04: Functional Programming in Python

**Course:** CSE-301 Software Construction and Development (UIT University)  
**Student:** Muhammad Akif Alvi (`24SP-028-SE`)  
**Date:** 12 Oct 2026  

This repository contains the implementation of **Lab 04**, focusing on Functional Programming concepts in Python such as higher-order functions, `map()`, `filter()`, `reduce()`, and recursion.

## 🧩 Tasks Included

### 1. Higher-Order Function (`Q1.py`)
* Implements `process_list(func, data)` which takes a function and a sequence of numbers, returning a new list with the function applied to each element.
* Tested with `square`, `cube`, and `double` functions.

### 2. Student Marks Pipeline (`Q2.py`)
* Processes a list of 10 student marks using functional tools:
  * **`map()`:** Curves grades by $+5\%$.
  * **`filter()`:** Extracts only passing marks ($\ge 50$).
  * **`reduce()`:** Computes the average of the passing marks.

### 3. Recursive List Flattening (`Q3.py`)
* Implements `flatten_list(nested_list)` using recursion to convert a deeply nested list into a single flat list.
* **Example:** `[1, [2, [3, 4], 5]]` $\rightarrow$ `[1, 2, 3, 4, 5]`

## ▶️ How to Run

Run each script individually using Python:

```bash
python Q1.py
python Q2.py
python Q3.py
```

## 🛠️ Requirements

* **Python 3.7+**
* Uses Python's standard library only (`functools`, `typing`).