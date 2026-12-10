"""Minimal HTTP load generator + latency statistics – stdlib only.

Safety: refuses to target anything other than localhost / private networks unless `allow_remote=True`
(the agents only pass that flag after the user confirmed a non-production test environment). Never point it at production.
"""
from __future__ import annotations
import ipaddress
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


def _is_local(host: str) -> bool:
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if not (ip.is_loopback or ip.is_private or ip.is_link_local):
                return False
        return True
    except (socket.gaierror, ValueError):
        return False


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p / 100
    f, c = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def run_load(url: str, users: int = 10, duration: float = 10.0, method: str = "GET", timeout: float = 10.0, allow_remote: bool = False,
             max_users: int = 200, max_duration: float = 300.0) -> dict:
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return {"error": "url must be http(s)://host[:port]/path"}
    if not allow_remote and not _is_local(u.hostname):
        return {"error": f"refusing to load-test '{u.hostname}': not localhost/private. Use a non-production environment and pass --allow-remote only after the user confirmed it."}
    users, duration = max(1, min(users, max_users)), max(1.0, min(duration, max_duration))
    lat: list[float] = []
    codes: dict[str, int] = {}
    lock = threading.Lock()
    stop = time.monotonic() + duration

    def worker() -> None:
        while time.monotonic() < stop:
            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(url, method=method, headers={"User-Agent": "pdlc-perf/1.0"})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    r.read()
                    code = str(r.status)
            except urllib.error.HTTPError as e:
                code = str(e.code)
            except Exception as e:  # noqa: BLE001 – network errors are data here
                code = type(e).__name__
            dt = (time.perf_counter() - t0) * 1000
            with lock:
                lat.append(dt)
                codes[code] = codes.get(code, 0) + 1

    start = time.monotonic()
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(users)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(duration + timeout + 5)
    elapsed = max(time.monotonic() - start, 0.001)
    lat.sort()
    total = len(lat)
    errors = sum(n for c, n in codes.items() if not (c.isdigit() and 200 <= int(c) < 400))
    return {"url": url, "method": method, "virtual_users": users, "duration_s": round(elapsed, 1), "requests": total,
            "throughput_rps": round(total / elapsed, 1), "error_rate_pct": round(100 * errors / total, 2) if total else 100.0, "status_counts": codes,
            "latency_ms": {"min": round(lat[0], 1) if lat else 0, "p50": round(percentile(lat, 50), 1), "p90": round(percentile(lat, 90), 1),
                           "p95": round(percentile(lat, 95), 1), "p99": round(percentile(lat, 99), 1), "max": round(lat[-1], 1) if lat else 0},
            "note": "Single-machine synthetic load (stdlib threads): indicative only. Use k6 / JMeter / Locust / Gatling for realistic, distributed or scripted scenarios."}


def evaluate(result: dict, p95_ms: float | None = None, error_rate_pct: float | None = None, min_rps: float | None = None) -> list[dict]:
    checks = []
    if "error" in result:
        return [{"check": "run", "passed": False, "detail": result["error"]}]
    if p95_ms is not None:
        checks.append({"check": f"p95 <= {p95_ms} ms", "actual": result["latency_ms"]["p95"], "passed": result["latency_ms"]["p95"] <= p95_ms})
    if error_rate_pct is not None:
        checks.append({"check": f"error rate <= {error_rate_pct}%", "actual": result["error_rate_pct"], "passed": result["error_rate_pct"] <= error_rate_pct})
    if min_rps is not None:
        checks.append({"check": f"throughput >= {min_rps} rps", "actual": result["throughput_rps"], "passed": result["throughput_rps"] >= min_rps})
    return checks
