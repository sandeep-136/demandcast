# Demandcast

Compare simple forecasting methods with a rolling-origin backtest: each method forecasts the next 14 days using only the data before the forecast, over and over, and is scored against what really happened.

Live demo: https://forecastlab-riac.onrender.com (free hosting: the first load after idle can take up to a minute)

A project by Sandeep Sagar

<p>
  <img src="docs/mobile-chart.png" alt="Demandcast on a phone: forecast chart for a level-jump series" width="300">
  <img src="docs/mobile-scores.png" alt="Demandcast scores table" width="300">
</p>

## What it is

- Generates fictional daily demand series (210 days) in four patterns, all with a weekly cycle: steady, growing, a level jump in the last 45 days, and random promotion spikes.
- Six methods, numpy only:
  - Naive (last value)
  - Seasonal naive (same day last week)
  - Moving average (last 7 days)
  - Exponential smoothing (alpha picked by a small grid on the history)
  - Holt-Winters additive (alpha, beta, gamma picked by a small grid on the history)
  - Regression (linear trend + weekday indicators, fitted on the last 120 days by least squares)
- Backtest: 6 forecast origins, 14 days each (days 126 to 209). Each forecast sees only earlier data.
- Scores: MAE and sMAPE per method, plus a chart of any forecast against what happened. A slider moves the forecast origin.
- Paste box: 30 or more numbers (up to 1000) with a repeat length of 7, 12 or none. It runs a 3-fold backtest and shows the method with the lowest MAE and its next forecast.

## Results (generated data only)

Seeds 1 to 10, mean sMAPE (lower is better), with the number of seeds where the method had the lowest MAE in brackets. Regenerate with `python -m app.evaluate`.

| Method | steady | trend | shift | spiky |
|---|---|---|---|---|
| Naive | 15.9% (0) | 13.4% (0) | 14.3% (0) | 18.4% (0) |
| Seasonal naive | 5.1% (0) | 5.7% (0) | 8.2% (0) | 9.3% (0) |
| Moving average | 8.6% (0) | 8.0% (0) | 10.1% (0) | 11.4% (0) |
| Exponential smoothing | 8.7% (0) | 8.3% (0) | 11.4% (0) | 11.2% (0) |
| Holt-Winters | 4.1% (2) | 3.9% (1) | 5.2% (10) | 7.8% (1) |
| Regression | 4.0% (8) | 3.6% (9) | 10.2% (0) | 6.9% (9) |

Read the table with care:

- The generator builds in a weekly cycle and, for steady and growing, a straight trend. Regression has that same shape, so it does well there almost by design.
- The level jump and promotion spikes are where the methods separate. Holt-Winters adapts after the jump; regression, which assumes one straight trend, does not.
- These are point forecasts. There is no prediction interval.
- Smoothing settings are chosen on the history only, never on the scored days.

## Tests

`pip install -r requirements-dev.txt && pytest` runs 19 tests, including:

- exact recovery of a trend + weekday series by the regression method;
- Holt-Winters within 1 unit on a clean weekly series;
- a no-leakage test for every method: changing the future values does not change a forecast;
- a hand-computed sMAPE value;
- API validation for bad kinds, bad pasted text and short input.

## How to run it

```
pip install -r requirements.txt
uvicorn app.main:app
```

Build command on Render: `pip install -r requirements.txt && python -m app.evaluate`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

## Limits

- Fictional data only. Real demand has holidays, stock-outs, price changes and missing days that none of these methods handle.
- Methods are deliberately simple and use fixed grids, not a tuned library.
- Pasted series are assumed to be evenly spaced and in time order.
