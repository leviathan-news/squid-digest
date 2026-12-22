# 🦑 Squid Digest 🏴‍☠️

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Built with 🏴‍☠️ by SQUID Pirates](https://img.shields.io/badge/built%20with-%F0%9F%8F%B4%E2%80%8D%E2%98%A0%EF%B8%8F%20by%20SQUID%20Pirates-purple)](https://leviathannews.xyz)

AI-powered daily digest generator that pulls top headlines from Leviathan News, processes them through LLM providers, and publishes to Ghost CMS. Built by SQUID pirates for the crypto seas!

<!-- DAILY_UPDATE_START -->
## 📊 Latest News Headlines (December 31, 2025)

### 🔥 Top Headlines
- **SEC scraps 20-year-old stock trading rule, opening the door to onchain markets
Rules 611 & 610(e) repealed: The SEC rescinded both 2005 Reg NMS rules, set to take effect 180 days after Federal Register publication while keeping best-execution duties and NBBO safeguards.
Boost for tokenized stocks: Venues can compete on settlement speed, custody, and AMMs alongside price, smoothing retail integrations for firms like Securitize and Superstate as Nasdaq (Q2 2027) and NYSE build tokenized equity venues.
Pushback ahead: Citadel Securities called the repeal "fatally flawed," and TD Securities warns legal challenges could push implementation past mid-2027.** [Coindesk](https://leviathannews.xyz/redirect/350973?utm_medium=digest&utm_source=digest&utm_campaign=news&skip_landing=true)
- **Notional Finance is shutting down after seven years, citing products that couldn't reach a large enough market** [𝕏/@NotionalFinance](https://leviathannews.xyz/redirect/351075?utm_medium=digest&utm_source=digest&utm_campaign=news&skip_landing=true)
- **OpenAI introduced GPT-6.2 Cyber, its top model for finding exploits, writing patches, and red-teaming fixes, and is expanding its Daybreak Blue alpha for GPT-6 Astra and GPT-6.1 Sol to defenders.** [𝕏/@OpenAI](https://leviathannews.xyz/redirect/350964?utm_medium=digest&utm_source=digest&utm_campaign=news&skip_landing=true)
- **$244B manager VanEck launches tokenised money market fund
VanEck and Superstate unveiled VAULT on Ethereum with State Street custody, offering GENIUS Act-compliant reserves ($1K min, 0.20% fee, USDC).** [Coindesk](https://leviathannews.xyz/redirect/351359?utm_medium=digest&utm_source=digest&utm_campaign=news&skip_landing=true)
- **Curve pauses new borrows on selected llamalend markets via emergency DAO, says no funds at risk** [𝕏/@CurveFinance](https://leviathannews.xyz/redirect/351200?utm_medium=digest&utm_source=digest&utm_campaign=news&skip_landing=true)

### 📈 Portfolio Performance
**Buy Strategy:** $10,782.62 (+7.83%) | [Full Analysis →](writeup/2026/12/22/signals_2026-12-22.md)
**Sell Strategy:** $7,439.99 (-25.60%) | [Full Analysis →](writeup/2026/12/22/signals_2026-12-22.md)

**GitHub:** 12-31-25 | [Archives](writeup/)
**digest.leviathannews.xyz:** 12-31-25 | [Archives](https://digest.leviathannews.xyz)

---
<!-- DAILY_UPDATE_END -->

## ⚓ About the Experiment

Squid Digest is a living experiment in AI-assisted trading signal generation. Every day at 5 AM PT, the system:

1. **📰 Fetches** the top crypto/tech news from [Leviathan News API](https://api.leviathannews.xyz)
2. **🤖 Analyzes** headlines using DeepSeek to generate trading signals
3. **💰 Backtests** signals against historical data with two strategies (Buy the News & Sell the News)
4. **📧 Publishes** results to Ghost CMS and emails subscribers
5. **📊 Updates** this README with the latest headlines and portfolio performance

**The Goal:** Can news sentiment predict crypto price movements? We're finding out in real-time, transparently, with full backtest results published daily.

**Key Features:**
- 🔥 Automated daily news digest generation
- 🎯 AI-generated trading signals for 50+ tokens
- 📈 Live portfolio tracking with benchmark comparisons (BTC, BTC+ETH, BTC+ETH+OPEN)
- 💬 Telegram integration for instant updates
- 🧪 Fully automated with GitHub Actions

**Want to dive deeper?** Check out our [technical documentation](docs/README.md) for architecture details, quickstart guide, and more.


## 🚀 Quick Links

- 📊 [Daily Trading Signals](writeup/) - Browse all historical signals
- 🌐 [digest.leviathannews.xyz](https://digest.leviathannews.xyz) - Read on Ghost CMS
- 📖 [Documentation](docs/README.md) - Technical docs, setup guides, and more

## 🤖 Credits & AI Collaboration

This project showcases "vibe coding" - the collaborative dance between human creativity and AI capabilities. This is the first fully AI "vibe coded" repository in the Leviathan News ecosystem.

**Built With:**
- **Claude (Anthropic)** - Architecture, implementation, testing, documentation
- **Cursor AI** - Rapid prototyping and code generation
- **ChatGPT (OpenAI)** - Problem-solving and alternative perspectives
- **Human Oversight** - Vision, decisions, security, validation

**Key Insight:** AI excels at boilerplate, tests, and standard patterns. Humans remain essential for security, architecture, and judgment calls. Together? Genuinely transformative. 🏴‍☠️

**Want to learn more?** Check out our [documentation](docs/README.md) for the full story, lessons learned, and technical details.

---

**License:** MIT | **Maintained by:** [Leviathan News](https://leviathannews.xyz) 🏴‍☠️🦑
