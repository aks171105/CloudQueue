# Local benchmark • 29 December 2026

Windows 11, i7-1355U, 16 GB host, Docker Desktop Linux engine 29.10.2 with 12 logical CPUs and 7.62 GiB. API container limit 512 MiB, Moto 1 GiB. Python 3.12 handlers in a threaded HTTP adapter, one polling thread, batch up to five, visibility three seconds, three receives. No Lambda runtime or cold start is measured.

[Raw data](../benchmarks/raw) for commit 7e5e558e130dec3f637fdd7c96a6e7a9344ed8f0. Run scripts/benchmark.ps1 after local startup. Locust 2.41.6, five new users per second, 450 ms pause per task, 100% unique POSTs. First run two users for six configured seconds to warm the service. The next runs use 20 seconds each including ramp. Actual Locust sample intervals are shorter. These are short observations, not a sustained capacity guarantee.

Environment | Users | File time | Measured s | Requests | Success | Errors | HTTP/s | Median ms | p95 ms | p99 ms | Persisted
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:
Local warm-up |2|231140|4.45|20|20|0%|4.49|29|62|62|20
Local Moto |5|231149|18.05|190|190|0%|10.53|27|51|97|190
Local Moto |10|231215|18.33|372|372|0%|20.29|27|62|77|372
Local Moto |25|231245|18.37|794|794|0%|43.22|60|160|200|794

Use *.final.json for exact shutdown counts and average, minimum and maximum. Periodic CSV snapshots can miss the last requests. The earlier 5e037cd series is retained for comparison but predates shutdown capture. Each .ids row records synthetic key, client start and response time. The plain .json counts successful independent GET checks after the load. Those checks are outside the HTTP rates. Here all measured requests were accepted POSTs, so aggregate HTTP/s equals accepted orders/s.

## Completion including queue and storage

Run `.venv/scripts/python load_tests/completion.py` on the captured files. It joins client starts to Processed timestamps emitted after successful writes in processed.jsonl. Client and Docker clocks can differ. The nearest-rank p99 includes queueing. Throughput divides confirmed orders by first start to last write log. The handler's processed_at is set before the write and is excluded from this calculation.

Users | Median ms | p99 ms | Completion span s | Persisted/s
---|---:|---:|---:|---:
2|49.86|90.03|4.48|4.47
5|57.22|136.17|18.08|10.51
10|71.98|200.90|18.36|20.26
25|8935.99|14491.97|32.83|24.18

Use 10 users for the portfolio example. Completion kept pace with submission and the sample is larger than at five users. At 25 users the serial worker and emulated services fell behind. The test does not isolate CPU versus network versus storage costs. The first 25-user attempt also showed substantial delay. Avoid extrapolating these rates to AWS.

To capture a fresh local log before stopping containers use PowerShell 7
```powershell
docker compose logs api --no-log-prefix | Select-String '"operation": "Processed"' | ForEach-Object { $_.Line } | Set-Content benchmarks/raw/processed.jsonl
```
Archive previous evidence first. Only runs whose complete log set is present are summarized.
