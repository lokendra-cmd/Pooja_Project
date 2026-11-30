# Entry-based portfolio methodology

Rebuilt on request: returns are measured from **Part A technical entry date/price** to **30 Oct 2026**, not from 3 Aug formation for invested sleeves.

## Capital rules

- Total capital: ₹2,000,000
- Five equal sleeves of ₹400,000 (20% each)
- **TECHM, ADANIPORTS, KOTAKBANK**: cash until entry date, then invested at entry price, marked to market through 30 Oct 2026
- **DRREDDY, BHARTIARTL**: no qualifying entry → sleeve remains **cash** (earns daily risk-free rate)
- Benchmark: NIFTY 50 Price Index over the same dates (₹20L notional)

## Entry inputs

| Symbol | Entry date | Entry price used | Basis | Note |
|---|---|---|---|---|
| TECHM | 2026-09-11 | 778.00 | adj_close | as documented |
| ADANIPORTS | 2026-09-09 | 1775.00 | close | documented 1875 was above day high 1785.9 → corrected to close |
| KOTAKBANK | 2026-09-29 | 409.25 | close | as documented (equals day high) |
| DRREDDY | — | — | cash | no entry |
| BHARTIARTL | — | — | cash | no entry |

## Key results (recomputed)

- Portfolio cumulative return: 7.3775%
- Benchmark cumulative return: -6.9475%
- Active return: 14.3251%
- Ending portfolio value: ₹2,147,550.50

Formation-basis exports were archived under `data/archive_formation_equalweight/`.
