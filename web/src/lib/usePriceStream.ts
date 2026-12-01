import { useEffect, useState } from "react";

type PriceTick = { symbol: string; price: number; ts: number };

const WS_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/^http/, "ws");

export function usePriceStream() {
  const [latestPrices, setLatestPrices] = useState<Record<string, number>>({});

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE}/ws/prices`);

    ws.onmessage = (event) => {
      const tick: PriceTick = JSON.parse(event.data);
      setLatestPrices((prev) => ({ ...prev, [tick.symbol]: tick.price }));
    };

    ws.onerror = (err) => console.error("WebSocket error", err);

    return () => ws.close();
  }, []);

  return latestPrices;
}
