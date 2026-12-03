import { useEffect, useState } from "react";
import type { Dataset, History } from "../types";

type Load<T> = { data: T | null; error: string | null };

function useJson<T>(url: string | null): Load<T> {
  const [state, setState] = useState<Load<T>>({ data: null, error: null });
  useEffect(() => {
    if (!url) return;
    let live = true;
    fetch(url, { cache: "no-cache" })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status} ${r.statusText}`))))
      .then((d: T) => live && setState({ data: d, error: null }))
      .catch((e: Error) => live && setState({ data: null, error: e.message }));
    return () => {
      live = false;
    };
  }, [url]);
  return state;
}

export const useDataset = () => useJson<Dataset>("./data/latest.json");
/** History is ~1-2 MB, so it is only fetched once a view needs it. */
export const useHistory = (needed: boolean) => useJson<History>(needed ? "./data/history.json" : null);
