import { useEffect, useState } from "react";

/**
 * Runs an async function (like an API call) and tracks its state.
 * Returns { status: "loading" | "ok" | "error", data, error, reload }.
 * While reloading, the previous data is kept so the screen does not flash empty.
 */
export function useAsync(asyncFn, deps) {
  const [state, setState] = useState({ status: "loading", data: null, error: null });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState((previous) => ({ ...previous, status: "loading" }));
    asyncFn()
      .then((data) => { if (!cancelled) setState({ status: "ok", data, error: null }); })
      .catch((error) => { if (!cancelled) setState({ status: "error", data: null, error }); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { ...state, reload: () => setTick((t) => t + 1) };
}