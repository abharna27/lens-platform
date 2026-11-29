import { useEffect, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { createChart, ColorType, CandlestickSeries } from "lightweight-charts";
import { getBars } from "../lib/api";

type Props = {
  symbol: string | null;
};

export function PriceChart({ symbol }: Props) {
  const chartContainerRef = useRef<HTMLDivElement>(null);

  const {
    data: bars,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["bars", symbol],
    queryFn: () => (symbol ? getBars(symbol, 200) : Promise.resolve([])),
    enabled: Boolean(symbol),
  });

  useEffect(() => {
    if (!chartContainerRef.current || !bars || bars.length === 0) return;

    const chart = createChart(chartContainerRef.current, {
      width: chartContainerRef.current.clientWidth,
      height: 450,
      layout: {
        background: { type: ColorType.Solid, color: "#18181b" },
        textColor: "#d4d4d8",
      },
      grid: {
        vertLines: { color: "#27272a" },
        horzLines: { color: "#27272a" },
      },
      timeScale: {
        borderColor: "#3f3f46",
      },
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#22c55e",
      downColor: "#ef4444",
      borderVisible: false,
      wickUpColor: "#22c55e",
      wickDownColor: "#ef4444",
    });

    // Lightweight Charts requires chronological sorting and unique dates
    const formattedData = bars
      .map((bar) => ({
        time: bar.ts.slice(0, 10),
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
      }))
      .sort((a, b) => a.time.localeCompare(b.time));

    const uniqueData = formattedData.filter(
      (item, index, self) => index === 0 || item.time !== self[index - 1].time
    );

    series.setData(uniqueData);
    chart.timeScale().fitContent();

    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      }
    };

    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
    };
  }, [bars]);

  if (!symbol) {
    return (
      <div
        style={{
          height: "450px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          border: "2px dashed #e4e4e7",
          borderRadius: "8px",
          color: "#71717a",
          fontSize: "0.95rem",
        }}
      >
        Select a stock from the watchlist to view its chart.
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <h2 style={{ margin: 0, fontSize: "1.25rem" }}>
          {symbol} <span style={{ fontSize: "0.85rem", color: "#71717a", fontWeight: "normal" }}>Daily Candles</span>
        </h2>
      </div>

      {isLoading && (
        <div
          style={{
            height: "450px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "#18181b",
            borderRadius: "8px",
            color: "#a1a1aa",
            gap: "0.75rem",
          }}
        >
          <div
            style={{
              width: "28px",
              height: "28px",
              border: "3px solid #3f3f46",
              borderTopColor: "#3b82f6",
              borderRadius: "50%",
              animation: "spin 1s linear infinite",
            }}
          />
          <p style={{ margin: 0, fontSize: "0.875rem" }}>Loading market data for {symbol}...</p>
        </div>
      )}

      {isError && (
        <div
          style={{
            height: "450px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "#fef2f2",
            border: "1px solid #fecaca",
            borderRadius: "8px",
            color: "#991b1b",
            padding: "2rem",
            gap: "0.75rem",
          }}
        >
          <p style={{ margin: 0, fontWeight: 600, fontSize: "1rem" }}>Failed to load chart data</p>
          <p style={{ margin: 0, fontSize: "0.85rem", color: "#b91c1c" }}>
            {error instanceof Error ? error.message : "Unknown error occurred"}
          </p>
          <button
            onClick={() => refetch()}
            style={{
              padding: "0.5rem 1rem",
              backgroundColor: "#dc2626",
              color: "white",
              border: "none",
              borderRadius: "6px",
              cursor: "pointer",
              fontSize: "0.875rem",
            }}
          >
            Retry
          </button>
        </div>
      )}

      {!isLoading && !isError && (!bars || bars.length === 0) && (
        <div
          style={{
            height: "450px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "#fafafa",
            border: "1px solid #e4e4e7",
            borderRadius: "8px",
            color: "#71717a",
          }}
        >
          No historical price data found for {symbol}. Run the historical data loader first.
        </div>
      )}

      <div
        ref={chartContainerRef}
        style={{
          width: "100%",
          height: "450px",
          borderRadius: "8px",
          overflow: "hidden",
          display: isLoading || isError || !bars || bars.length === 0 ? "none" : "block",
        }}
      />
    </div>
  );
}
