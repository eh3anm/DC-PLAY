<div align="center">

# 🧠 DC-PLAY v3.0 — Adaptive AI & Game Theory Lab

**An intelligent Iterated Prisoner's Dilemma (D/C) platform featuring Bayesian Opponent Inference, Tabular Q-Learning RL, 2nd-Order Markov Prediction, 10×10 Axelrod Tournaments, Evolutionary Replicator Dynamics, and an interactive bilingual Web Lab + CLI — with zero external dependencies.**

**آزمایشگاه هوشمند نظریه بازی‌ها و معمای زندانی تکرارشونده (قیچی / کاغذ) با استنتاج بیزی، یادگیری تقویتی Q-Learning، پیش‌بین زنجیره مارکوف، تورنمنت اکسلراد ۱۰×۱۰، شبیه‌سازی تکاملی و رابط وب تعاملی دوزبانه — بدون نیاز به هیچ کتابخانه خارجی.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/Version-3.0.0-0F766E?style=for-the-badge)](pyproject.toml)
[![AI Agents](https://img.shields.io/badge/AI%20Agents-10%20Strategies-C2410C?style=for-the-badge)](dc_game/strategies.py)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library-171A21?style=for-the-badge)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)

[English](#-english-documentation) • [فارسی](#-مستندات-فارسی)

</div>

---

## 📸 Visual Showcase / پیش‌نمایش تصویری

<p align="center">
  <img src="assets/screenshots/web-arena.png" alt="DC-PLAY Interactive Web Arena with Live Bayesian AI Brain Telemetry" width="90%" />
</p>

<p align="center">
  <img src="assets/screenshots/web-tournament.png" alt="DC-PLAY 10x10 Axelrod Tournament Leaderboard & Heatmap" width="90%" />
</p>

<details>
  <summary>🧬 View Evolutionary Replicator Dynamics & CLI Tournament / مشاهده شبیه‌سازی تکاملی و خروجی ترمینال</summary>
  <p align="center">
    <img src="assets/screenshots/web-evolution.png" alt="Evolutionary Replicator Dynamics Chart" width="90%" />
  </p>
  <p align="center">
    <img src="assets/screenshots/cli-tournament.png" alt="CLI Axelrod Tournament Output" width="88%" />
  </p>
</details>

---

## 🇬🇧 English Documentation

### Overview & Key Features

**DC-PLAY v3.0** upgrades the classic *Defect (`D` / Scissors) vs. Cooperate (`C` / Paper)* game into a complete **Game Theory & Adaptive AI Research Lab** accessible via both a modern **interactive local Web UI (`--web`)** and a rich **CLI**.

- **10 Built-in AI Agents (Adaptive + Classical):**
  - `bayesian_meta` (**Bayesian Meta-Reasoner**): Maintains live posterior probabilities over 6 opponent archetypes via Bayes' rule, measures Shannon entropy in bits, and computes a discounted multi-step best response.
  - `q_learning` (**Tabular Q-Learning RL Agent**): Learns state-action $Q(s,a)$ values online using Bellman updates and decaying $\epsilon$-greedy exploration.
  - `markov_predictor` (**2nd-Order Markov Chain Predictor**): Estimates $P(\text{opponent next} \mid \text{last 2 joint rounds})$ with Laplace smoothing and balances immediate payoff against future cooperation value.
  - `generous_tft` (**Generous Tit-for-Tat**) & `gradual` (**Gradual Escalator**): Noise-resilient reciprocal strategies that break accidental retaliation spirals.
  - `tit_for_tat`, `pavlov` (*Win-Stay, Lose-Shift*), `grim_trigger`, `opportunistic`, and `random`.
- **Interactive Bilingual Web Arena (`python3 main.py --web`):**
  - Play live rounds against any AI with real-time **AI Brain Telemetry** (live Bayesian belief bars, Q-table snapshot, or Markov cooperation probability) and cumulative score sparklines.
  - Run **10×10 Axelrod Round-Robin Tournaments** with interactive pairwise payoff heatmaps.
  - Simulate **Evolutionary Replicator Dynamics** across generations and watch dominant strategies emerge.
  - Instant **English (LTR) / Persian (RTL)** switcher.
- **Noisy Channel Simulation (`--noise`):** Simulate real-world miscommunication where moves flip probabilistically ($0\%$ to $50\%$).
- **Zero External Dependencies:** Powered exclusively by Python 3.10+ standard library + backed by 11 automated `unittest` tests.

### Getting Started

```bash
# 1. Clone the repository
git clone https://github.com/eh3anm/DC-PLAY.git
cd DC-PLAY

# 2. Launch the Interactive Web Game Theory Lab
python3 main.py --web
# Open http://127.0.0.1:8765

# 3. Or run CLI modes directly
python3 main.py --list-agents
python3 main.py --mode tournament --rounds 40 --noise 0.05
python3 main.py --mode evolve --generations 30
python3 main.py --mode aivai --games 2 --rounds 8 --ai1 bayesian_meta --ai2 q_learning --no-pause

# 4. Run the automated test suite
python3 -m unittest discover -s tests -v
```

### Project Structure

```text
DC-PLAY/
├── assets/screenshots/        # Web Lab & CLI showcase screenshots
├── dc_game/
│   ├── static/index.html      # Zero-dependency bilingual Web Lab UI
│   ├── cli.py                 # CLI runner, tournament & evolution tables
│   ├── engine.py              # Payoff matrix, noise engine & telemetry
│   ├── storage.py             # UTF-8 & JSONL match logging
│   ├── strategies.py          # 10 AI agents (Bayesian, Q-Learning, Markov, Classical)
│   ├── tournament.py          # Axelrod round-robin & replicator dynamics
│   └── web.py                 # Local HTTP server & JSON REST API
├── tests/test_dc_game.py      # Unit & Web API integration tests
├── main.py
├── pyproject.toml
├── LICENSE                    # MIT License
└── README.md
```

---

<div dir="rtl">

## 🇮🇷 مستندات فارسی

### معرفی و ویژگی‌های کلیدی

نسخه سوم **DC-PLAY** بازی کلاسیک قیچی (`D` / خیانت) و کاغذ (`C` / همکاری) را به یک **آزمایشگاه کامل هوش مصنوعی و نظریه بازی‌ها** تبدیل کرده است که هم از طریق **رابط وب تعاملی (`--web`)** و هم از طریق **ترمینال (CLI)** بدون نیاز به هیچ کتابخانه خارجی اجرا می‌شود.

- **۱۰ عامل هوش مصنوعی (تطبیقی + کلاسیک):**
  - **استنتاج بیزی (`bayesian_meta`):** پس از هر راند با قانون بیز احتمال الگوی رفتاری حریف را میان ۶ مدل مختلف به‌روزرسانی کرده و بهترین پاسخ چندمرحله‌ای را انتخاب می‌کند.
  - **یادگیری تقویتی (`q_learning`):** عامل Q-Learning جدولی که با معادله بلمن ارزش حالت-عمل را در حین بازی یاد می‌گیرد.
  - **پیش‌بین زنجیره مارکوف (`markov_predictor`):** الگوی حرکت حریف را با زنجیره مارکوف مرتبه ۲ و هموارسازی لاپلاس مدل‌سازی می‌کند.
  - **استراتژی‌های مقاوم به نویز و کلاسیک:** `generous_tft`، `gradual`، `tit_for_tat`، `pavlov`، `grim_trigger`، `opportunistic` و `random`.
- **رابط وب تعاملی دوزبانه (`python3 main.py --web`):**
  - رقابت زنده با هر ۱۰ عامل همراه با نمایشگر **تله‌متری ذهن هوش مصنوعی** (نمودار باورهای بیزی، جدول Q و احتمال همکاری).
  - اجرای **تورنمنت ۱۰×۱۰ اکسلراد** همراه با جدول رده‌بندی و نقشه حرارتی امتیازهای زوجی.
  - شبیه‌سازی **پویایی تکاملی (Replicator Dynamics)** در طول نسل‌ها و مشاهده غلبه استراتژی‌های پایدار.
- **شبیه‌سازی نویز کانال (`--noise`):** بررسی اثر خطای تصادفی در انتخاب حرکت‌ها روی همکاری و بخشش استراتژی‌ها.

### راه‌اندازی و اجرا

</div>

```bash
# ۱. کلون کردن مخزن
git clone https://github.com/eh3anm/DC-PLAY.git
cd DC-PLAY

# ۲. اجرای آزمایشگاه وب تعاملی
python3 main.py --web
# سپس آدرس http://127.0.0.1:8765 را باز کنید

# ۳. اجرای تورنمنت اکسلراد و شبیه‌سازی تکاملی در ترمینال
python3 main.py --mode tournament --rounds 40 --noise 0.05
python3 main.py --mode evolve --generations 30

# ۴. اجرای تست‌های خودکار
python3 -m unittest discover -s tests -v
```

---

## 📄 License & Author / مجوز و نویسنده

- **License:** Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for full details.
- **مجوز:** این پروژه تحت مجوز **MIT** منتشر شده است. برای جزئیات بیشتر فایل [`LICENSE`](LICENSE) را مطالعه کنید.
- **Author / نویسنده:** [Ehsan Khodadust (`@eh3anm`)](https://github.com/eh3anm)
