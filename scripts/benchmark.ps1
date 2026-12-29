param([int[]]$Users=@(2,5,10,25),[int]$Seconds=20)
$ErrorActionPreference='Stop'
foreach($n in $Users){
 if($n -lt 1 -or $n -gt 50 -or $Seconds -gt 120 -or $Seconds -lt 5){throw "Unsafe run"}
 $env:RUN="benchmarks/raw/$(Get-Date -Format yyyyMMdd-HHmmss)-$n"
 $duration=if($n -eq 2){6}else{$Seconds}
 git rev-parse HEAD | Set-Content "$env:RUN.sha"
 .venv/scripts/locust -f load_tests/locustfile.py --headless -u $n -r 5 -t "${duration}s" --csv $env:RUN --only-summary --stop-timeout 6
 $code=$LASTEXITCODE
 .venv/scripts/python load_tests/check.py
 if($LASTEXITCODE -or $code){throw "Inspect $env:RUN"}
}
