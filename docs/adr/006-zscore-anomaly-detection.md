# ADR 006: Z-Score Anomaly Detection Over Machine Learning

## Status
Accepted

## Context
In Phase 4, Lens needs an anomaly detection capability to identify days with unusual price movements for a tracked stock. These flagged events will surface in analytics views, trigger future alerts, and provide grounded facts for the AI agent to explain in Phase 5.

We evaluated two main approaches:
1. **Machine Learning Models (e.g., Isolation Forest, Autoencoders, LSTMs):** Flexible for multi-feature non-linear patterns, but require training pipelines, labeled or carefully curated datasets, model serialization/versioning, hyperparameter tuning, and heavy ML dependencies.
2. **Statistical Z-Score Thresholding (`detect_anomalies`):** Computes daily percentage returns (`pct_change`), measures how many standard deviations each day sits from the historical mean (`z = (pct_change - mean) / std`), and flags days where `|z| > threshold` (default `2.5`).

## Decision
Adopt **statistical z-score anomaly detection** on daily percentage returns in `backend/app/packs/markets/analytics.py` for this stage of Lens.

## Consequences
### Positive
- **Explainability:** Every flagged anomaly has an exact, human-readable mathematical explanation (e.g., *"this day's return was 3.2 standard deviations above average"*), which pairs directly with an AI agent that must explain real data rather than guess.
- **Zero Training or Infrastructure Overhead:** Works immediately out of the box on existing OHLCV bars using `pandas`, with no training jobs, model registries, or extra dependencies.
- **Small-Dataset Friendly:** Performs reliably on ~500 daily bars per symbol without overfitting.
- **Clean Abstraction:** Encapsulated behind `detect_anomalies(df, threshold)`, making it easy to swap or augment with more advanced models in later phases without changing callers.

### Tradeoffs
- **Distributional Assumptions:** Financial returns exhibit "fat tails" (extreme moves happen more often than a Gaussian bell curve predicts), so a fixed z-score threshold can occasionally flag clustered volatile days.
- **Single-Bar Scope:** Evaluates individual day-to-day returns rather than multi-day structural regime shifts or cross-indicator patterns.
