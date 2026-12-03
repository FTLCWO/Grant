import { useEffect, useMemo } from "react";
import { Compare } from "./components/Compare";
import { FilterBar } from "./components/FilterBar";
import { Methodology } from "./components/Methodology";
import { StockDetail } from "./components/StockDetail";
import { StockList } from "./components/StockList";
import { Summary } from "./components/Summary";
import { TargetLadder } from "./components/TargetLadder";
import { SectionTitle, Skeleton } from "./components/ui";
import { useDataset, useHistory } from "./lib/data";
import { applyFilters, DEFAULT_FILTERS, type Filters } from "./lib/filter";
import { href, useRoute, type Route } from "./lib/router";
import { useLocalStorage, useToggleList } from "./lib/store";

function Nav({ route, watchCount, compareCount }: { route: Route; watchCount: number; compareCount: number }) {
  const [dark, setDark] = useLocalStorage<{ on: boolean | null }>("vsd.theme", { on: null });
  const isDark = dark.on ?? window.matchMedia("(prefers-color-scheme: dark)").matches;
  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", isDark ? "#1d1b1a" : "#ffe3dc");
  }, [isDark]);
  const tabs: [string, string, boolean][] = [
    ["Screen", href.home, route.page === "home"],
    [`Watchlist${watchCount ? ` (${watchCount})` : ""}`, href.watchlist, route.page === "watchlist"],
    [`Compare${compareCount ? ` (${compareCount})` : ""}`, href.compare([]), route.page === "compare"],
    ["Method", href.methodology, route.page === "methodology"],
  ];
  return (
    <div className="border-b-4 border-ink">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 pt-[max(0.5rem,env(safe-area-inset-top))]">
        <a href={href.home} className="py-2 text-lg font-extrabold tracking-tight">
          Value Screener <span className="text-claret">Daily</span>
        </a>
        <button
          type="button"
          onClick={() => setDark({ on: !isDark })}
          className="grid size-11 place-items-center rounded-full text-lg hover:bg-paper-2"
          aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
        >
          <span aria-hidden>{isDark ? "☀" : "☾"}</span>
        </button>
      </div>
      <nav aria-label="Main" className="mx-auto max-w-5xl px-2">
        <ul className="flex overflow-x-auto">
          {tabs.map(([label, to, on]) => (
            <li key={to}>
              <a
                href={to}
                aria-current={on ? "page" : undefined}
                className={`flex h-11 items-center px-2 text-sm font-semibold whitespace-nowrap sm:px-3 ${on ? "border-b-4 border-claret" : "text-ink-2"}`}
              >
                {label}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}

function Footer({ asOf }: { asOf?: string }) {
  return (
    <footer className="mt-12 border-t border-rule py-6 text-xs leading-relaxed text-ink-2">
      <p className="mb-2">
        <strong className="text-ink">Not investment advice.</strong> Value Screener Daily is an automated screen built
        from free third-party data that may be delayed, incomplete or wrong. Analyst targets are opinions, not
        forecasts you can rely on. Do your own research and consider speaking to a licensed adviser before investing.
      </p>
      <p>
        Data as of {asOf ?? "–"}. <a href={href.methodology} className="inline-flex min-h-11 items-center underline">How the screen works</a>.
      </p>
    </footer>
  );
}

export default function App() {
  const route = useRoute();
  const { data, error } = useDataset();
  const history = useHistory(route.page === "stock");
  const [filters, setFilters] = useLocalStorage<Filters>("vsd.filters", DEFAULT_FILTERS);
  const watch = useToggleList("vsd.watchlist");
  const compare = useToggleList("vsd.compare", 3);

  // A shared #/compare?t=A,B link replaces the saved compare list.
  const { setList: setCompare } = compare;
  const routeTickers = route.page === "compare" ? route.tickers.join(",") : "";
  useEffect(() => {
    if (routeTickers) setCompare(routeTickers.split(","));
  }, [routeTickers, setCompare]);

  const stocks = useMemo(() => data?.stocks ?? [], [data]);
  const sectors = useMemo(() => [...new Set(stocks.map((s) => s.sector))].sort(), [stocks]);
  const filtered = useMemo(() => applyFilters(stocks, filters), [stocks, filters]);
  const picks = useMemo(() => stocks.filter((s) => s.top_pick).slice(0, 10), [stocks]);

  useEffect(() => {
    const t = route.page === "stock" ? `${route.ticker} · ` : "";
    document.title = `${t}Value Screener Daily`;
  }, [route]);

  let body;
  if (error) {
    body = (
      <div className="py-16 text-center">
        <h1 className="mb-2 text-2xl font-extrabold">Today's data could not be loaded</h1>
        <p className="text-ink-2">{error}. Check your connection and reload.</p>
      </div>
    );
  } else if (!data) {
    return (
      <>
        <Nav route={route} watchCount={watch.list.length} compareCount={compare.list.length} />
        <Skeleton />
      </>
    );
  } else if (route.page === "stock") {
    const s = stocks.find((x) => x.ticker === route.ticker);
    body = s ? (
      <StockDetail
        s={s}
        history={history.data}
        starred={watch.has(s.ticker)}
        toggleStar={() => watch.toggle(s.ticker)}
        inCompare={compare.has(s.ticker)}
        toggleCompare={() => compare.toggle(s.ticker)}
        compareCount={compare.list.length}
      />
    ) : (
      <p className="py-16 text-center">
        {route.ticker} is not in today's screen. <a href={href.home} className="underline">Back to all stocks</a>
      </p>
    );
  } else if (route.page === "watchlist") {
    const list = stocks.filter((s) => watch.has(s.ticker)).sort((a, b) => b.composite - a.composite);
    body = (
      <section className="pt-4">
        <h1 className="mb-1 text-3xl font-extrabold">Watchlist</h1>
        <p className="mb-4 text-sm text-ink-2">Stocks you starred, saved on this device.</p>
        {list.length ? (
          <>
            <StockList stocks={list} isStarred={watch.has} toggleStar={watch.toggle} />
            {list.length > 1 && (
              <a href={href.compare(list.slice(0, 3).map((s) => s.ticker))} className="mt-4 inline-flex h-11 items-center rounded border border-ink px-4 text-sm font-bold">
                Compare top {Math.min(3, list.length)}
              </a>
            )}
          </>
        ) : (
          <p className="py-8 text-center text-ink-2">Tap ☆ next to any stock to add it here.</p>
        )}
      </section>
    );
  } else if (route.page === "compare") {
    body = <Compare all={stocks} tickers={compare.list} setTickers={compare.setList} />;
  } else if (route.page === "methodology") {
    body = <Methodology data={data} />;
  } else {
    body = (
      <>
        <Summary data={data} />
        {picks.length > 0 && (
          <section className="mt-8" aria-labelledby="ladder">
            <SectionTitle id="ladder">Target ladder · top {picks.length} picks</SectionTitle>
            <TargetLadder stocks={picks} />
          </section>
        )}
        <section className="mt-8" aria-labelledby="ranked">
          <SectionTitle id="ranked">Ranked list</SectionTitle>
          <FilterBar f={filters} set={setFilters} sectors={sectors} shown={filtered.length} />
          <StockList stocks={filtered} isStarred={watch.has} toggleStar={watch.toggle} />
        </section>
      </>
    );
  }

  return (
    <>
      <Nav route={route} watchCount={watch.list.length} compareCount={compare.list.length} />
      {data?.sample && (
        <p className="bg-claret px-4 py-1.5 text-center text-xs font-semibold text-paper">
          Sample data: fictional companies and random numbers, for previewing the app.
        </p>
      )}
      <main className="mx-auto max-w-5xl px-4">
        {body}
        <Footer asOf={data?.as_of} />
      </main>
    </>
  );
}
