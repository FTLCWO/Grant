import { useCallback, useEffect, useState } from "react";

export function useLocalStorage<T>(key: string, initial: T): [T, (v: T | ((p: T) => T)) => void] {
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return initial;
      const saved = JSON.parse(raw);
      // Merge objects so settings added in a later version get their defaults.
      const isObj = (x: unknown) => typeof x === "object" && x !== null && !Array.isArray(x);
      return isObj(initial) && isObj(saved) ? { ...initial, ...saved } : (saved as T);
    } catch {
      return initial;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* storage full or disabled: keep working in memory */
    }
  }, [key, value]);
  return [value, setValue];
}

export function useToggleList(key: string, max = Infinity) {
  const [list, setList] = useLocalStorage<string[]>(key, []);
  const toggle = useCallback(
    (t: string) =>
      setList((l) => (l.includes(t) ? l.filter((x) => x !== t) : l.length >= max ? [...l.slice(1), t] : [...l, t])),
    [setList, max],
  );
  return { list, toggle, setList, has: (t: string) => list.includes(t) };
}
