"""Production telemetry analysis over plain-text / JSON-lines logs."""
from __future__ import annotations
import json
import re
import statistics
from collections import Counter

LEVEL = re.compile(r"\b(DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\b")
LAT = re.compile(r"(?:latency|duration|took|elapsed)[=: ]+(\d+(?:\.\d+)?)\s*(ms|s)?", re.I)
STATUS = re.compile(r"\b(?:status|HTTP)[=: ]+([1-5]\d\d)\b", re.I)
EXC = re.compile(r"\b([A-Z][A-Za-z]+(?:Error|Exception))\b")

SYNTHETIC_SAMPLE = """\
2026-01-01T10:00:01Z INFO  GET /api/items status=200 latency=48ms
2026-01-01T10:00:02Z INFO  GET /api/items status=200 latency=52ms
2026-01-01T10:00:09Z WARN  slow query on items latency=910ms
2026-01-01T10:01:11Z ERROR POST /api/items status=500 latency=1320ms TimeoutError: db pool exhausted
2026-01-01T10:01:13Z ERROR POST /api/items status=500 latency=1280ms TimeoutError: db pool exhausted
2026-01-01T10:02:00Z INFO  GET /api/items/42 status=200 latency=61ms
2026-01-01T10:03:30Z INFO  POST /api/items status=201 latency=95ms
"""


def analyze(text: str) -> dict:
    levels, statuses, excs = Counter(), Counter(), Counter()
    lat_ms: list[float] = []
    lines = [l for l in text.splitlines() if l.strip()]
    for l in lines:
        data = None
        if l.lstrip().startswith("{"):
            try: data = json.loads(l)
            except ValueError: pass
        if data:
            lv = str(data.get("level", "")).upper(); levels[lv or "INFO"] += 1
            if "status" in data: statuses[str(data["status"])] += 1
            if "latency_ms" in data: lat_ms.append(float(data["latency_ms"]))
            if data.get("error"): excs[str(data["error"])[:60]] += 1
            continue
        m = LEVEL.search(l)
        levels[(m.group(1).replace("WARNING", "WARN").replace("FATAL", "CRITICAL")) if m else "INFO"] += 1
        if (s := STATUS.search(l)): statuses[s.group(1)] += 1
        if (t := LAT.search(l)): lat_ms.append(float(t.group(1)) * (1000 if (t.group(2) or "ms").lower() == "s" else 1))
        for e in EXC.findall(l): excs[e] += 1
    total_req = sum(statuses.values())
    err_req = sum(v for k, v in statuses.items() if k.startswith("5"))
    p95 = round(statistics.quantiles(lat_ms, n=20)[-1], 1) if len(lat_ms) >= 2 else (lat_ms[0] if lat_ms else None)
    anomalies = []
    if total_req and err_req / total_req > 0.01:
        anomalies.append({"type": "error_rate", "severity": "high" if err_req / total_req > 0.05 else "medium",
                          "detail": f"5xx rate {err_req}/{total_req} = {err_req / total_req:.1%} (SLO <1%)"})
    if p95 and p95 > 500:
        anomalies.append({"type": "latency", "severity": "medium", "detail": f"p95 latency {p95} ms exceeds 500 ms target"})
    for e, c in excs.items():
        if c >= 2:
            anomalies.append({"type": "repeated_exception", "severity": "high", "detail": f"{e} occurred {c} times"})
    return {"lines": len(lines), "levels": dict(levels), "status_codes": dict(statuses), "requests": total_req, "errors_5xx": err_req,
            "error_rate": round(err_req / total_req, 4) if total_req else 0.0,
            "latency_ms": {"count": len(lat_ms), "p50": statistics.median(lat_ms) if lat_ms else None, "p95": p95, "max": max(lat_ms) if lat_ms else None},
            "top_exceptions": excs.most_common(5), "anomalies": anomalies}
