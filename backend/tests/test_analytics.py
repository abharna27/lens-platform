import pandas as pd

from app.packs.markets.analytics import relative_strength_index, simple_moving_average


def test_sma_basic():
    df = pd.DataFrame({"close": [1, 2, 3, 4, 5]})
    sma = simple_moving_average(df, window=3)
    assert sma.iloc[2] == 2.0  # average of 1, 2, 3
    assert sma.iloc[4] == 4.0  # average of 3, 4, 5

def test_rsi_all_gains_approaches_100():
    df = pd.DataFrame({"close": list(range(1, 20))})  # strictly increasing
    rsi = relative_strength_index(df, window=14)
    assert rsi.iloc[-1] > 90  # all gains, no losses -> RSI near 100