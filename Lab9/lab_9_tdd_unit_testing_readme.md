# CSE-301 — Lab 09: Test-Driven Development & Unit Testing

**Course:** CSE-301 Software Construction and Development (UIT University)

**Student:** Muhammad Akif Alvi (`24SP-028-SE`)

**Date:** 07 Dec 2026

This repository contains the implementation of **Lab 09**, focusing on **Test-Driven Development (TDD)** and **Unit Testing** in Python using `pytest`.

## 🧩 Tasks Included

### 1. Temperature Converter (`temperature.py` & `Q1.py`)
* Implements `to_celsius(fahrenheit)` and `to_fahrenheit(celsius)`.
* Covers freezing/boiling points, negative values, decimals, and invalid types (`None`, `str`, `bool`).
* **Result:** `16 passed`

### 2. String Utilities (`string_utils.py` & `test_string_utils.py`)
* Implements:
  * `reverse_string(s)` — Reverses a given string.
  * `is_palindrome(s)` — Case-insensitive palindrome check.
  * `count_vowels(s)` — Counts vowels (`a, e, i, o, u`) in a string.
* Validates input types and raises `TypeError` for non-string inputs.
* **Result:** `26 passed`

### 3. Bank Account (`bank_account.py` & `test_bank_account.py`)
* Implements `BankAccount` with `deposit(amount)`, `withdraw(amount)`, and `get_balance()`.
* **Rules:** Initial balance is `0`, deposits/withdrawals must be positive numbers, no overdrafts, and invalid transactions do not alter the balance.
* **Result:** `19 passed`

### 4. Shopping Cart (`shopping_cart.py` & `test_shopping_cart.py`)
* Implements `ShoppingCart` with `add_item(name, price, quantity)`, `remove_item(name)`, `get_total()`, `get_item_count()`, and `apply_discount(percentage)`.
* **Rules:** Positive price, quantity $> 0$, discount between $0$ and $100$, updates quantity for duplicate items, and raises `KeyError` when removing a missing product.
* **Result:** `27 passed`

## ▶️ How to Run Tests

```bash
pip install pytest

python -m pytest Q1.py -v
python -m pytest test_string_utils.py -v
python -m pytest test_bank_account.py -v
python -m pytest test_shopping_cart.py -v
```

## 🛠️ Requirements

* **Python 3.12+** (or 3.7+)
* **`pytest`**