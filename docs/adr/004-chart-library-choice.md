# ADR 004: Charting Library Choice (TradingView Lightweight Charts)

## Status
Accepted

## Context
In Phase 2, Lens requires an interactive price chart to display historical OHLCV (Open, High, Low, Close, Volume) candlestick bars for tracked financial entities. Financial market charts require high-frequency panning, time-scale zooming, precise crosshairs, and smooth rendering across hundreds or thousands of daily or minute-level candles.

We evaluated four main options:
1. **D3.js:** Maximum flexibility, but requires building financial charting primitives (time-axes, candlesticks, crosshairs, responsive resizing) from scratch, creating heavy maintenance overhead.
2. **Chart.js:** Great general-purpose charting library, but primarily designed for standard business charts (bar, pie, line); financial candlestick plugins are community-maintained and less performant on large time-series datasets.
3. **Recharts:** Clean React-native declarative component model, but SVG-based rendering degrades in performance when rendering thousands of candlestick candles, especially when zooming and panning.
4. **TradingView Lightweight Charts:** Purpose-built, canvas-rendered financial charting library developed by TradingView.

## Decision
Adopt **TradingView Lightweight Charts (`lightweight-charts` v5)** for rendering market charts in Lens.

Key factors:
- **Canvas-Based Rendering:** Renders high volumes of time-series data smoothly with minimal memory footprint, avoiding SVG DOM tree bloat.
- **Built-In Financial Primitives:** First-class native support for candlestick, bar, line, and volume histogram series without third-party plugins.
- **Interactive User Experience:** Built-in time-scale navigation, mouse-wheel and touch zooming, crosshair inspection, and kinetic scrolling out of the box.
- **Lightweight Footprint:** Highly optimized bundle size (~40KB minified and gzipped) with zero external dependencies.

## Consequences
### Positive
- Production-grade financial charting aesthetic and UX matching modern trading terminals.
- High frame-rate zooming and panning over years of daily market bars.
- Clear separation between React component lifecycle and imperative canvas chart operations via `useRef` and `useEffect`.

### Tradeoffs
- Imperative API: Requires manual chart initialization, data setting, resize observation, and cleanup (`chart.remove()`) inside React lifecycle hooks rather than purely declarative JSX elements.
- Strict data format requirements: Requires strictly sorted, unique chronological timestamps (`YYYY-MM-DD` or UNIX seconds).
