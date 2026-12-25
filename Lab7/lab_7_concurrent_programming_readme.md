# CSE-301 — Lab 07: Concurrent Programming

**Course:** CSE-301 Software Construction and Development (UIT University)

**Student:** Muhammad Akif Alvi (`24sp-028-se`)

**Date:** 23 Nov 2026

This repository contains the implementation of **Lab 07**, covering **Multithreading**, **Multiprocessing**, the **Global Interpreter Lock (GIL)**, and **Inter-Process Data Sharing** in Python.

## 🧩 Tasks Included

### 1. Two Threads Printing Messages (`Q1.py`)

* Creates two threads (`Thread A` and `Thread B`) that print messages 5 times each simultaneously.

* Demonstrates interleaving output during concurrent execution.

### 2. Named Threads (`Q2.py`)

* Creates three named threads: **`Reader`** (reads `data.txt`), **`Writer`** (appends lines to `data.txt`), and **`Logger`** (logs activity).

* Each thread prints its name along with the current line number.

### 3. Thread Pause Using `sleep()` (`Q3.py`)

* Simulates thread priority using `time.sleep()`: `Thread A` sleeps for `0.1s` and `Thread B` sleeps for `0.3s`.

### 4. Process Creation (`Q4.py`)

* Uses `multiprocessing.Process` to run two separate processes:

  * **Process 1:** Prints numbers `1–10`.

  * **Process 2:** Prints letters `A–Z`.

### 5. Threads vs. Processes Benchmark (`Q5.py`)

* Runs a CPU-bound loop ($1$ to $5,000,000$) using **2 threads** vs. **2 processes** and compares execution time.

* **Sample Result:**

  * `2 Threads Time:` `~0.516s`

  * `2 Processes Time:` `~0.513s`

### 6. Inter-Process Data Sharing (`Q6.py`)

* Demonstrates that separate processes do not share global variables directly.

* Uses `multiprocessing.Value('i', 0)` with `multiprocessing.Lock()` to safely share and increment a counter across 2 processes, producing the expected final count of **`200000`**.

## ▶️ How to Run

```bash
python Q1.py
python Q2.py
python Q3.py
python Q4.py
python Q5.py
python Q6.py
```

## 🛠️ Requirements

* **Python 3.7+**

* Uses Python's standard library only (`threading`, `multiprocessing`, `time`).