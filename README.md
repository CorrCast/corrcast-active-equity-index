# CorrCast Active Equity Index

How much of a simulated equity strategy's growth comes from its entry signal, its position size and its short volatility exposure? This replay separates the three decisions across 1,877 dated observations from September 28, 2009 through January 27, 2017.

![Three simulated balance paths starting at $10,000](balances.svg)

## Results

| Simulation | Ending balance | Cumulative return | CAGR | Maximum drawdown |
| --- | ---: | ---: | ---: | ---: |
| Fixed · one ES contract | $45,971.90 | +359.72% | 23.13% | −11.22% |
| Paired · one ES and one short VX | $133,031.90 | +1,230.32% | 42.33% | −19.11% |
| Scaled · variable ES only | $207,993.60 | +1,979.94% | 51.28% | −33.05% |
| Reference · normalized ES closes | $21,627.30 | +116.27% | 11.09% | −19.65% |

Each case starts at $10,000. The reference follows percentage changes in the closing series. The other cases apply contract multipliers. Capital at risk differs substantially. The scaled case reaches 21 contracts without a margin constraint. These are historical spreadsheet simulations, and the paired case has an unresolved execution timing issue.

## How the trade is selected

Both modules take long E-mini S&P 500 (ES) exposure from the workbook's 9:30 observation to 16:00. The intermediate 12:30 price cancels when the two price moves are added. Each index point is worth $50.

- **A · Reversal.** The SPY open exceeds its previous close while ES falls between 6:30 and 9:30.
- **B · Continuation.** ES rises between 6:30 and 9:30.

The workbook scores both candidates each day. It deducts $1.70 on nonzero gross trades and computes five-observation averages of their net profits. The selector uses only prior scores.

1. Choose A when the sum of the last two selected profits exceeds the mean of the last six.
2. Otherwise stay flat if B's five-day average, averaged across six observations, exceeds A's corresponding value.
3. Otherwise choose A if its latest five-day average is below B's, or B in all other cases.

The selected module must also satisfy its entry condition. Startup follows the workbook's partial histories. The scaled version rounds the prior ES balance divided by $10,000 to the nearest contract. The paired version keeps ES fixed and subtracts the VX open-to-close change times $1,000 when selected ES profit is nonzero.

## Profit attribution

| Selected module | Nonzero ES days | Fixed ES profit | Short VX profit | Combined |
| --- | ---: | ---: | ---: | ---: |
| A | 120 | $9,583.50 | $20,400 | $29,983.50 |
| B | 198 | $26,388.40 | $66,660 | $93,048.40 |
| Total | 318 | $35,971.90 | $87,060 | $123,031.90 |

Short VX accounted for **70.76% of paired profit**. Across the 318 rows, daily leg profits had a correlation of +0.715 including zero-filled missing VX observations. Short VX gained $116,510 on winning ES days and lost $29,450 on losing ES days. It amplified equity losses in aggregate. The paired maximum drawdown was 7.89 percentage points deeper than fixed ES.

## Execution and data audit

- **Timing.** The equity signal needs the 9:30 observation and SPY opening price. A daily VX open may precede that decision. The workbook cannot establish a simultaneous executable entry. A stronger test would use the first tradable ES and VX quotes after the signal with aligned time zones.
- **Outcome-dependent participation.** The spreadsheet uses realized nonzero ES profit to switch on VX. Four of 322 eligible entries had zero ES movement. Charging the ES fee and including VX on all eligible entries, with selector history unchanged, produces $133,600.10. This sensitivity test leaves the VX opening-time problem unresolved.
- **Missing prices.** The original lookups returned zero on 43 unmatched SPY dates and 43 unmatched VX dates. Three nonzero ES trades lacked a VX match. These were April 16, 2013, August 19, 2014 and January 19, 2015.
- **Validation.** The Python replay matched both module profit series, selected ES profit, short VX profit and all four balance paths across 1,877 rows to within $0.000001. The intraday ES quotes come from cached external links. This validates the calculations only.
- **Scope.** The model omits VX commissions, slippage, funding, margin calls and explicit contract roll adjustments. There is no independent out-of-sample test.

## Run the project

Download [active.py](active.py) and run with Python 3.10 or later.

```bash
python -m pip install numpy pandas matplotlib openpyxl XlsxWriter
python active.py
```

The default run uses synthetic prices. For a local CSV use `python active.py data.csv`. Supply ascending unique dates and columns Date, Gap, Early, Entry, Close, VXMove. Gap is SPY open divided by prior close minus one. Early, Entry and Close are ES levels at 6:30, 9:30 and 16:00. VXMove is VX close minus open in points. Blank VX moves contribute zero.

To run the workbook checks, use `python active.py "CorrCast Active Equity Index.xlsx"` with a saved, calculated copy. The original workbook and price feeds are private.

Each run replaces **Active_Equity_Review.xlsx**, **equity.png** and **daily.csv**. The review workbook contains a dashboard, annual returns and session-level decisions. The first and last calendar years are partial.
