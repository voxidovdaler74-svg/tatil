$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$url = 'https://upload.wikimedia.org/wikipedia/commons/7/74/Snow_covered_tree_landscape_%28Unsplash%29.jpg'
Invoke-WebRequest -Uri $url -OutFile 'static/winter.jpg' -UseBasicParsing
Write-Host 'Fon rasmi yuklandi. Brauzerni yangilang.'
