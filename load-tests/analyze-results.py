import json
import urllib.request
import urllib.parse
from pathlib import Path

evidence = Path("docs/evidence")
reports = Path("docs/reports")
reports.mkdir(parents=True, exist_ok=True)

def analyze(mode):
    prefix = evidence / f"phase7-{mode}"

    summary = json.loads(
        Path(f"{prefix}-k6.json").read_text()
    )

    window = dict(
        line.split("=", 1)
        for line in Path(f"{prefix}-window.txt").read_text().splitlines()
    )

    assert window["exit_code"] == "0"

    queries = {
        "queue": "sum(securestream_queue_length)",
        "running": 'sum(securestream_jobs{status="running"})',
        "queued": 'sum(securestream_jobs{status="queued"})',
        "worker_health": "securestream_worker_up",
    }

    history = {}

    for name, query in queries.items():
        params = urllib.parse.urlencode({
            "query": query,
            "start": window["start"],
            "end": window["metrics_end"],
            "step": 15,
        })

        url = "http://127.0.0.1:9090/api/v1/query_range?" + params

        with urllib.request.urlopen(url, timeout=20) as response:
            data = json.load(response)

        assert data["status"] == "success"
        history[name] = data["data"]["result"]

    Path(f"{prefix}-prometheus.json").write_text(
        json.dumps(history, indent=2) + "\n"
    )

    def samples(name):
        return [
            float(value)
            for series in history[name]
            for _, value in series["values"]
        ]

    def metric(name, field):
        m = summary["metrics"][name]
        return m.get("values", m)[field]

    queue = samples("queue")
    running = samples("running")

    assert queue, "No queue samples found"

    duration = int(window["end"]) - int(window["start"])
    jobs = metric("successful_jobs", "count")

    return {
        "jobs": jobs,
        "duration": duration,
        "jobs_per_min": round(jobs * 60 / duration, 2),
        "requests": metric("http_reqs", "count"),
        "http_p95": round(metric("http_req_duration", "p(95)"), 2),
        "submit_p95": round(metric("submit_latency", "p(95)"), 2),
        "job_avg": round(metric("job_completion_time", "avg") / 1000, 2),
        "job_p95": round(metric("job_completion_time", "p(95)") / 1000, 2),
        "peak_queue": max(queue),
        "final_queue": queue[-1],
        "peak_running": max(running) if running else "N/A",
    }

before = analyze("baseline")
after = analyze("tuned")

reduction = (1 - after["duration"] / before["duration"]) * 100
improvement = (before["duration"] / after["duration"] - 1) * 100

lines = [
    "# SecureStream Performance Benchmark",
    "",
    "## Methodology",
    "",
    "50 concurrent k6 virtual users submitted one generation job each.",
    "Both runs used a fixed simulated generation duration of 60 seconds.",
    "The isolated local benchmark used worker concurrency 4 and 8.",
    "WAF remained enabled. Edge rate limiting was relaxed only in the benchmark.",
    "",
    "| Metric | Baseline | Optimized |",
    "|---|---:|---:|",
]

labels = {
    "jobs": "Successful jobs",
    "duration": "Total wall-clock duration (seconds)",
    "jobs_per_min": "Completed jobs per minute",
    "requests": "HTTP requests",
    "http_p95": "HTTP p95 latency (ms)",
    "submit_p95": "Submission p95 latency (ms)",
    "job_avg": "Average job completion (seconds)",
    "job_p95": "P95 job completion (seconds)",
    "peak_queue": "Peak sampled broker queue",
    "final_queue": "Final sampled broker queue",
    "peak_running": "Peak sampled running jobs",
}

for key, label in labels.items():
    lines.append(f"| {label} | {before[key]} | {after[key]} |")

lines += [
    "",
    f"Total duration reduction: {reduction:.2f}%.",
    f"Completed-job throughput improvement: {improvement:.2f}%.",
    "",
    "## Trade-offs",
    "",
    "Higher worker concurrency improved job throughput but increased HTTP tail latency.",
    "Concurrency 8 is a throughput-oriented tuning option, not an unconditional production default.",
    "Additional repeated tests and resource capacity calibration are recommended.",
    "",
    "## Limitations",
    "",
    "Local simulated generation workload, one measured run per configuration.",
    "Queue metrics are sampled at 15-second intervals.",
    "Wall-clock throughput includes test account preparation.",
    "Machine specifications, k6 results, container resource samples and Prometheus data are retained in docs/evidence.",
]

report = "\n".join(lines) + "\n"

(reports / "performance-report.md").write_text(report)
print(report)
print("SUCCESS | Performance comparison report created")
