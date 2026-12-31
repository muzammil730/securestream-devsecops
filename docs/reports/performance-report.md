# SecureStream Performance Benchmark

## Methodology

50 concurrent k6 virtual users submitted one generation job each.
Both runs used a fixed simulated generation duration of 60 seconds.
The isolated local benchmark used worker concurrency 4 and 8.
WAF remained enabled. Edge rate limiting was relaxed only in the benchmark.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Successful jobs | 50 | 50 |
| Total wall-clock duration (seconds) | 804 | 451 |
| Completed jobs per minute | 3.73 | 6.65 |
| HTTP requests | 3315 | 1836 |
| HTTP p95 latency (ms) | 60.15 | 1826.99 |
| Submission p95 latency (ms) | 2668.01 | 2080.45 |
| Average job completion (seconds) | 417.18 | 235.66 |
| P95 job completion (seconds) | 735.73 | 380.42 |
| Peak sampled broker queue | 116.0 | 52.0 |
| Final sampled broker queue | 0.0 | 0.0 |
| Peak sampled running jobs | 4.0 | 8.0 |

Total duration reduction: 43.91%.
Completed-job throughput improvement: 78.27%.

## Trade-offs

Higher worker concurrency improved job throughput but increased HTTP tail latency.
Concurrency 8 is a throughput-oriented tuning option, not an unconditional production default.
Additional repeated tests and resource capacity calibration are recommended.

## Limitations

Local simulated generation workload, one measured run per configuration.
Queue metrics are sampled at 15-second intervals.
Wall-clock throughput includes test account preparation.
Machine specifications, k6 results, container resource samples and Prometheus data are retained in docs/evidence.

## Broker queue interpretation

baseline: peak sampled database queued jobs = 49.0
tuned: peak sampled database queued jobs = 43.0

Broker queue entries are not unique generation jobs.
Reconciliation redispatch may contribute duplicate queue messages.
This explanation requires further investigation.
Both runs completed 50 successful jobs and drained the broker queue.
Worker concurrency 4 remains the default due to the HTTP latency trade-off.

## Evidence security

Gitleaks blocked 101 JWT tokens in k6 JSON exports before commit.
The evidence sanitization script removed these tokens and verified
that performance metrics remained unchanged.
Run the sanitization script before staging future benchmark exports.
