<div align="center">

# 🎮 DC-PLAY — Iterated Prisoner's Dilemma (D/C Game)

**A modular, terminal-based Iterated Prisoner's Dilemma game supporting Player vs Player, Player vs AI, and AI vs AI simulations.**

**بازی ترمینالی معمای زندانی تکرارشونده (قیچی / کاغذ) با پشتیبانی از حالت‌های بازیکن در برابر بازیکن، بازیکن در برابر هوش مصنوعی و هوش مصنوعی در برابر هوش مصنوعی.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0.0-0EA5E9?style=for-the-badge)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library-8B5CF6?style=for-the-badge)](pyproject.toml)

[English](#-english-documentation) • [فارسی](#-مستندات-فارسی)

</div>

---

## 📸 Visual Showcase / پیش‌نمایش تصویری

<p align="center">
  <img src="assets/screenshots/aivai-simulation.png" alt="DC-PLAY AI vs AI Simulation" width="88%" />
</p>

<p align="center">
  <img src="assets/screenshots/pvai-gameplay.png" alt="DC-PLAY Player vs AI Gameplay" width="88%" />
</p>

<details>
  <summary>🧪 View Automated Test Suite Output / مشاهده خروجی تست‌های خودکار</summary>
  <p align="center">
    <img src="assets/screenshots/test-suite.png" alt="DC-PLAY Unit Tests" width="88%" />
  </p>
</details>

---

## 🇬🇧 English Documentation

### Overview & Key Features

**DC-PLAY** is an interactive CLI implementation of the **Iterated Prisoner's Dilemma** (locally inspired by *Defect / Cooperate* — *Scissors `D` / Paper `C`*). Players or AI agents make simultaneous choices across configurable games and rounds to maximize their cumulative score.

- **Three Game Modes:**
  - **Player vs Player (PvP):** Hidden prompt input via `getpass` so players cannot see each other's moves on a shared terminal.
  - **Player vs AI (PvAI):** Play against an AI agent using fair simultaneous move resolution (AI decides solely from previous rounds).
  - **AI vs AI (AIvAI):** Simulate strategy matchups automatically with optional deterministic seeds (`--seed`).
- **Built-in AI Strategies:**
  - `tit_for_tat`: Starts with Cooperate (`C`) and mirrors the opponent's previous move.
  - `opportunistic`: Opens with Defect (`D`), then cooperates unless the opponent cooperates twice consecutively.
- **Payoff Matrix:**

| Player 1 \ Player 2 | `C` (Cooperate / کاغذ) | `D` (Defect / قیچی) |
| :--- | :---: | :---: |
| **`C` (Cooperate / کاغذ)** | `+3` / `+3` | `0` / `+5` |
| **`D` (Defect / قیچی)** | `+5` / `0` | `+1` / `+1` |

- **Structured Match Logging:** Records per-round winners (`winner_log.txt`), match totals (`total_score.txt`), and structured JSONL match history (`match_history.jsonl`) in `logs/`.
- **Zero External Dependencies:** Built cleanly with the Python 3.10+ standard library and backed by a `unittest` test suite.

### Tech Stack

- **Language:** Python 3.10+ (`dataclasses`, `enum`, `argparse`, `unittest`, `pathlib`, `json`, `getpass`)
- **Packaging:** `pyproject.toml` (`setuptools`)

### Getting Started

#### Prerequisites
- Python **3.10** or higher

#### Installation & Running Locally

```bash
# 1. Clone the repository
git clone https://github.com/eh3anm/DC-PLAY.git
cd DC-PLAY

# 2. Run interactively (no external packages required)
python3 main.py

# Or run as a Python module
python3 -m dc_game
```

Optional editable install to register the `dc-play` CLI command:

```bash
pip install -e .
dc-play
```

### Usage Examples

```bash
# Interactive mode (prompts for games, rounds, and mode)
python3 main.py

# Run an AI vs AI tournament (2 games × 5 rounds) without pausing
python3 main.py --mode aivai --games 2 --rounds 5 --ai1 tit_for_tat --ai2 opportunistic --no-pause

# Play against the Tit-for-Tat AI for 1 game of 5 rounds
python3 main.py --mode pvai --games 1 --rounds 5 --ai2 tit_for_tat

# Run the automated unit test suite
python3 -m unittest discover -s tests -v
```

### Project Structure

```text
DC-PLAY/
├── assets/
│   └── screenshots/
│       ├── aivai-simulation.png
│       ├── pvai-gameplay.png
│       └── test-suite.png
├── dc_game/
│   ├── __init__.py       # Package exports & version
│   ├── __main__.py       # `python -m dc_game` entry point
│   ├── cli.py            # Interactive CLI, flags & ANSI scoreboard
│   ├── engine.py         # Payoff matrix, enums & simultaneous round engine
│   ├── storage.py        # UTF-8 & JSONL match logging
│   └── strategies.py     # Tit-for-Tat & Opportunistic AI strategies
├── tests/
│   └── test_dc_game.py   # Unit tests for rules, fairness & logging
├── main.py               # Top-level executable script
├── pyproject.toml        # Project metadata & CLI entry point
├── LICENSE               # MIT License
└── README.md
```

---

<div dir="rtl">

## 🇮🇷 مستندات فارسی

### معرفی و ویژگی‌های کلیدی

پروژه **DC-PLAY** پیاده‌سازی ماژولار و ترمینالی از **معمای زندانی تکرارشونده (Iterated Prisoner's Dilemma)** با نمادهای **قیچی (`D` / خیانت)** و **کاغذ (`C` / همکاری)** است. در هر راند، بازیکنان یا عوامل هوشمند به‌صورت هم‌زمان تصمیم می‌گیرند تا بیشترین امتیاز را کسب کنند.

- **سه حالت بازی:**
  - **بازیکن در برابر بازیکن (PvP):** دریافت مخفی انتخاب‌ها با `getpass` تا بازیکنان روی یک سیستم انتخاب یکدیگر را نبینند.
  - **بازیکن در برابر هوش مصنوعی (PvAI):** اجرای عادلانه و هم‌زمان (عامل هوشمند فقط حرکات راندهای قبلی را می‌بیند).
  - **هوش مصنوعی در برابر هوش مصنوعی (AIvAI):** شبیه‌سازی رقابت استراتژی‌ها با امکان تنظیم `seed` برای تکرارپذیری نتایج.
- **استراتژی‌های هوشمند داخلی:**
  - `tit_for_tat`: با همکاری (`C`) شروع می‌کند و سپس آخرین حرکت حریف را تکرار می‌کند.
  - `opportunistic`: با قیچی (`D`) شروع می‌کند، سپس همکاری می‌کند و تنها زمانی دوباره قیچی می‌آورد که حریف دو بار پشت سر هم کاغذ آورده باشد.
- **قوانین امتیازدهی:**
  - هر دو قیچی (`D` در برابر `D`): **۱ امتیاز** برای هر بازیکن.
  - هر دو کاغذ (`C` در برابر `C`): **۳ امتیاز** برای هر بازیکن.
  - یک قیچی و یک کاغذ (`D` در برابر `C`): **۵ امتیاز** برای قیچی و **۰ امتیاز** برای کاغذ.
- **ثبت لاگ ساختاریافته:** ذخیره نتایج راندها و مسابقات در پوشه `logs/` شامل فایل‌های `winner_log.txt`، `total_score.txt` و `match_history.jsonl`.
- **بدون نیاز به کتابخانه خارجی:** نوشته‌شده با کتابخانه استاندارد پایتون ۳.۱۰+ همراه با تست‌های واحد خودکار.

### فناوری‌های استفاده‌شده

- **زبان برنامه‌نویسی:** Python 3.10+ (`dataclasses`, `enum`, `argparse`, `unittest`, `pathlib`, `json`, `getpass`)
- **بسته‌بندی پروژه:** `pyproject.toml` (`setuptools`)

### راه‌اندازی و اجرا

#### پیش‌نیازها
- پایتون نسخه **3.10** یا بالاتر

</div>

```bash
# کلون کردن مخزن
git clone https://github.com/eh3anm/DC-PLAY.git
cd DC-PLAY

# اجرای تعاملی بازی
python3 main.py

# اجرای شبیه‌سازی هوش مصنوعی در برابر هوش مصنوعی
python3 main.py --mode aivai --games 2 --rounds 5 --ai1 tit_for_tat --ai2 opportunistic --no-pause

# اجرای تست‌های واحد
python3 -m unittest discover -s tests -v
```

---

## 📄 License & Author / مجوز و نویسنده

- **License:** Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for full details.
- **مجوز:** این پروژه تحت مجوز **MIT** منتشر شده است. برای جزئیات بیشتر فایل [`LICENSE`](LICENSE) را مطالعه کنید.
- **Author / نویسنده:** [Ehsan Khodadust (`@eh3anm`)](https://github.com/eh3anm)
