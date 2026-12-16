# Package all 4 Lambda functions into dist/*.zip for uploading to s3://<bucket>/lambda/
$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null

$funcs = @("create_booking", "list_bookings", "cancel_booking", "export_ical")
foreach ($fn in $funcs) {
    $src = Join-Path $root "backend\$fn\lambda_function.py"
    $zip = Join-Path $dist "$fn.zip"
    if (Test-Path $zip) { Remove-Item $zip -Force }
    Compress-Archive -Path $src -DestinationPath $zip -CompressionLevel Optimal
    Write-Host "Packaged $zip"
}
Write-Host "Done! Upload dist/*.zip to s3://<your-bucket>/lambda/ before deploying iac/template-w2-api.yaml."
