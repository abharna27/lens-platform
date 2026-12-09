import { type FormEvent, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { askAgent } from "../lib/api";

export function AgentChat() {
  const [question, setQuestion] = useState("");

  const mutation = useMutation({
    mutationFn: (q: string) => askAgent(q),
  });

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || mutation.isPending) return;
    mutation.mutate(trimmed);
  };

  return (
    <section
      style={{
        marginTop: "2rem",
        padding: "1.25rem",
        border: "1px solid #e4e4e7",
        borderRadius: "8px",
        backgroundColor: "#fafafa",
      }}
    >
      <h3 style={{ margin: "0 0 0.75rem 0", fontSize: "1.05rem", color: "#18181b" }}>
        Ask Lens AI
      </h3>

      <form onSubmit={handleSubmit} style={{ display: "flex", gap: "0.5rem" }}>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about recent prices or news (e.g., How is TCS.NS doing?)"
          disabled={mutation.isPending}
          style={{
            flex: 1,
            padding: "0.6rem 0.75rem",
            borderRadius: "6px",
            border: "1px solid #d4d4d8",
            fontSize: "0.95rem",
          }}
        />
        <button
          type="submit"
          disabled={mutation.isPending || !question.trim()}
          style={{
            padding: "0.6rem 1.25rem",
            borderRadius: "6px",
            border: "none",
            backgroundColor: mutation.isPending || !question.trim() ? "#93c5fd" : "#2563eb",
            color: "white",
            fontWeight: 600,
            cursor: mutation.isPending || !question.trim() ? "not-allowed" : "pointer",
          }}
        >
          {mutation.isPending ? "Thinking..." : "Ask"}
        </button>
      </form>

      {mutation.isPending && (
        <p style={{ margin: "0.75rem 0 0 0", fontSize: "0.875rem", color: "#52525b" }}>
          Querying market data and generating answer...
        </p>
      )}

      {mutation.isError && (
        <div
          style={{
            marginTop: "0.75rem",
            padding: "0.75rem",
            backgroundColor: "#fef2f2",
            border: "1px solid #fecaca",
            borderRadius: "6px",
            color: "#991b1b",
            fontSize: "0.875rem",
          }}
        >
          Error: {mutation.error instanceof Error ? mutation.error.message : "Failed to reach agent"}
        </div>
      )}

      {mutation.data && !mutation.isPending && (
        <div
          style={{
            marginTop: "0.75rem",
            padding: "0.9rem 1rem",
            backgroundColor: "white",
            border: "1px solid #e4e4e7",
            borderRadius: "6px",
            color: "#18181b",
            fontSize: "0.95rem",
            lineHeight: 1.5,
            whiteSpace: "pre-wrap",
          }}
        >
          {mutation.data.answer}
        </div>
      )}
    </section>
  );
}
