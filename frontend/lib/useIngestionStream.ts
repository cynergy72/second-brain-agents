"use client";

import { useEffect, useRef, useState } from "react";
import { API_BASE } from "./api";

export interface IngestionEvent {
  type: string;
  file_id: number;
  status?: string;
  step?: string;
  message?: string;
  name?: string;
}

/** Subscribe to the backend SSE ingestion feed. Returns the latest event and a live flag. */
export function useIngestionStream(onEvent?: (e: IngestionEvent) => void) {
  const [live, setLive] = useState(false);
  const cbRef = useRef(onEvent);
  cbRef.current = onEvent;

  useEffect(() => {
    const es = new EventSource(`${API_BASE}/api/ingestion/stream`);
    es.onopen = () => setLive(true);
    es.onerror = () => setLive(false);
    es.addEventListener("ingestion", (ev) => {
      try {
        cbRef.current?.(JSON.parse((ev as MessageEvent).data));
      } catch {
        /* ignore */
      }
    });
    return () => es.close();
  }, []);

  return { live };
}
