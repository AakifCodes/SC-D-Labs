# CSE-301 — Lab 08: Abstract Data Types (ADT)

**Course:** CSE-301 Software Construction and Development (UIT University)

**Student:** Muhammad Akif Alvi (`24sp-028-se`)

**Date:** 30 Nov 2026

This repository contains the implementation of **Lab 08**, covering the design and implementation of **Abstract Data Types (ADTs)** in Python.

## 🧩 Tasks Included

### 1. Matrix ADT (`Matrix`)
Represents a 2D dense numeric matrix with standard operations:
* `get(row, col)` / `set(row, col, value)` — Access or update elements.
* `add(other)` — Element-wise matrix addition.
* `multiply(other)` — Matrix multiplication.
* `transpose()` — Returns the transposed matrix.
* `display()` — Prints the matrix row by row.

### 2. Sparse Matrix ADT (`SparseMatrix`)
Efficiently stores matrices where most elements are zero using **COO** (Coordinate list) and converts to **CSR** (Compressed Sparse Row) format:
* `set(row, col, value)` / `get(row, col)` — Stores only non-zero values.
* `add(other)` & `transpose()` — Sparse arithmetic and transposition.
* `to_dense()` — Converts back to a full 2D list.
* `to_csr()` — Returns `(values, col_index, row_ptr)`.
* `non_zero_count()` — Returns the total number of non-zero elements.

### 3. Undo/Redo ADT (`UndoRedoManager`)
Implements a text editor's **Undo/Redo** history using two **Stack ADTs** (Python lists):
* `write(text)` — Appends text to the document and records the action.
* `delete(n_chars)` — Removes the last $n$ characters and saves them for undo.
* `undo()` — Reverts the most recent action and pushes it to the redo stack.
* `redo()` — Re-applies the last undone action.
* `display()` — Shows the current document text.

## ▶️ How to Run

Run each script individually using Python:

```bash
python task1.py
python task2.py
python task3.py
```

## 🛠️ Requirements

* **Python 3.7+**
* Uses Python's standard library only (no external packages required).