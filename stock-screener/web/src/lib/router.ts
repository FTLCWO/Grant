import { useEffect, useState } from "react";

export type Route =
  | { page: "home" }
  | { page: "watchlist" }
  | { page: "stock"; ticker: string }
  | { page: "compare"; tickers: string[] }
  | { page: "methodology" };

export function parse(hash: string): Route {
  const h = hash.replace(/^#\/?/, "");
  const [path, query = ""] = h.split("?");
  const parts = path.split("/").filter(Boolean);
  if (parts[0] === "stock" && parts[1]) return { page: "stock", ticker: decodeURIComponent(parts[1]).toUpperCase() };
  if (parts[0] === "watchlist") return { page: "watchlist" };
  if (parts[0] === "methodology") return { page: "methodology" };
  if (parts[0] === "compare") {
    const t = new URLSearchParams(query).get("t") ?? "";
    return { page: "compare", tickers: t.split(",").filter(Boolean).slice(0, 3) };
  }
  return { page: "home" };
}

export const href = {
  home: "#/",
  watchlist: "#/watchlist",
  methodology: "#/methodology",
  stock: (t: string) => `#/stock/${encodeURIComponent(t)}`,
  compare: (ts: string[]) => `#/compare?t=${ts.map(encodeURIComponent).join(",")}`,
};

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const on = () => {
      setRoute(parse(window.location.hash));
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}
