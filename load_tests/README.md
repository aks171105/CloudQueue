# Load client

From the repository root start Compose and run `./scripts/benchmark.ps1`. The PowerShell driver selects 2, 5, 10 and 25 users at five spawns per second. Override with `./scripts/benchmark.ps1 -Users 5,10 -Seconds 30`. The two-user warm-up always uses six seconds. Set PAUSE to seconds between tasks. For mixed traffic set `$env:MIXED='1'` before starting. An immediate GET may find 404, which counts as an expected observation. check.py verifies eventual persistence separately. For custom spawn rates use this local example.

```powershell
$env:RUN="benchmarks/raw/$(Get-Date -Format yyyyMMdd-HHmmss)-custom"
.venv/scripts/locust -f load_tests/locustfile.py --headless -u 5 -r 2 -t 20s --csv $env:RUN
.venv/scripts/python load_tests/check.py
```

The separate cloud.py probe has never been run against AWS. Only after explicit budget and traffic approval, use one process and one user, short-lived AWS credentials and AWS_DEFAULT_REGION. Set APPROVED_ENDPOINT to the verified stack endpoint including /dev and APPROVED_AWS_PROBE to YES for that shell only. Use `.venv/scripts/locust -f load_tests/cloud.py --headless -H $env:APPROVED_ENDPOINT -u 1 -r 1 -t 20s`. It signs up to five submission requests per process. Clear authorization afterwards. Never reuse this as a stress test.
