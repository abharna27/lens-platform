import pandas as pd


def bars_to_dataframe(bars: list[dict]) -> pd.DataFrame:
    """Convert a list of OHLCV dicts into a pandas DataFrame indexed by time."""
    df = pd.DataFrame(bars)
    df["ts"] = pd.to_datetime(df["ts"])
    df = df.set_index("ts").sort_index()
    return df


def simple_moving_average(df: pd.DataFrame, window: int = 20) -> pd.Series:
    """The average closing price over the last `window` bars."""
    return df["close"].rolling(window=window).mean()


def relative_strength_index(df: pd.DataFrame, window: int = 14) -> pd.Series:
    """
    RSI measures momentum: how much recent gains dominate recent losses,
    scaled 0-100. Above 70 is often read as "overbought," below 30 as
    "oversold" — not a guarantee of anything, just a common heuristic.
    """
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=window).mean()
    avg_loss = loss.rolling(window=window).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def correlation_matrix(price_series: dict[str, pd.Series]) -> pd.DataFrame:
    """
    price_series: {"TCS.NS": Series of closes, "INFY.NS": Series of closes, ...}
    Returns a symmetric matrix of correlation coefficients between each pair.
    """
    combined = pd.DataFrame(price_series)
    return combined.corr()