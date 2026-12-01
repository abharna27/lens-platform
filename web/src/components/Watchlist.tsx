import { useQuery } from "@tanstack/react-query";
import { getEntities } from "../lib/api";
import { usePriceStream } from "../lib/usePriceStream";

type Props = {
  selectedSymbol: string | null;
  onSelect: (symbol: string) => void;
};

export function Watchlist({ selectedSymbol, onSelect }: Props) {
  const latestPrices = usePriceStream();
  const {
    data: entities,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["entities"],
    queryFn: getEntities,
  });

  if (isLoading) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            style={{
              height: "44px",
              backgroundColor: "#f4f4f5",
              borderRadius: "6px",
              animation: "pulse 1.5s infinite ease-in-out",
            }}
          />
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div
        style={{
          padding: "0.75rem",
          backgroundColor: "#fef2f2",
          border: "1px solid #fecaca",
          borderRadius: "6px",
          color: "#991b1b",
          fontSize: "0.875rem",
        }}
      >
        <p style={{ margin: "0 0 0.5rem 0", fontWeight: 500 }}>Failed to load watchlist</p>
        <p style={{ margin: "0 0 0.75rem 0", fontSize: "0.75rem", color: "#b91c1c" }}>
          {error instanceof Error ? error.message : "Network error"}
        </p>
        <button
          onClick={() => refetch()}
          style={{
            padding: "0.35rem 0.75rem",
            fontSize: "0.75rem",
            backgroundColor: "#dc2626",
            color: "white",
            border: "none",
            borderRadius: "4px",
            cursor: "pointer",
          }}
        >
          Try Again
        </button>
      </div>
    );
  }

  if (!entities || entities.length === 0) {
    return (
      <p style={{ color: "#71717a", fontSize: "0.875rem", margin: 0 }}>
        No stocks tracked yet.
      </p>
    );
  }

  return (
    <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "0.35rem" }}>
      {entities.map((e) => {
        const isSelected = e.symbol === selectedSymbol;
        const livePrice = latestPrices[e.symbol];
        return (
          <li key={e.id}>
            <button
              onClick={() => onSelect(e.symbol)}
              style={{
                width: "100%",
                textAlign: "left",
                padding: "0.6rem 0.75rem",
                borderRadius: "6px",
                border: isSelected ? "1px solid #2563eb" : "1px solid transparent",
                backgroundColor: isSelected ? "#eff6ff" : "transparent",
                color: isSelected ? "#1d4ed8" : "#18181b",
                cursor: "pointer",
                transition: "all 0.15s ease",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontWeight: 600, fontSize: "0.95rem" }}>{e.symbol}</span>
                {livePrice !== undefined && (
                  <span style={{ fontSize: "0.85rem", fontWeight: 600, color: "#16a34a" }}>
                    {livePrice.toFixed(2)}
                  </span>
                )}
              </div>
              <div
                style={{
                  fontSize: "0.75rem",
                  color: isSelected ? "#3b82f6" : "#71717a",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {e.name}
              </div>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
