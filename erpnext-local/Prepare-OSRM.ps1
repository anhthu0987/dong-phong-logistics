param([switch]$Download, [ValidateSet('vietnam','hcm-region','danang')][string]$Dataset='danang', [string]$Memory='6g', [string]$MemorySwap='8g', [int]$Threads=1)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$data=Join-Path $PSScriptRoot 'osrm-data'
New-Item -ItemType Directory -Force $data | Out-Null
if ($Download) {
  Invoke-WebRequest 'https://download.geofabrik.de/asia/vietnam-latest.osm.pbf' -OutFile (Join-Path $data 'vietnam.osm.pbf')
}
if (!(Test-Path (Join-Path $data 'vietnam.osm.pbf'))) { throw 'Missing Vietnam OSM PBF; run with -Download first.' }
if ($Dataset -eq 'hcm-region' -and !(Test-Path (Join-Path $data 'hcm-region.osm.pbf'))) {
  # Development coverage: HCMC and surrounding area. Preserve the national source.
  docker run --rm -v "${data}:/data" debian:bookworm-slim sh -c 'apt-get update -qq && apt-get install -y -qq osmium-tool && osmium extract -b 105.5,10,107.5,11.7 -s complete_ways /data/vietnam.osm.pbf -o /data/hcm-region.osm.pbf'
  if ($LASTEXITCODE -ne 0) { throw 'Regional OSM extraction failed' }
}
if ($Dataset -eq 'danang' -and !(Test-Path (Join-Path $data 'danang.osm.pbf'))) {
  docker run --rm -v "${data}:/data" debian:bookworm-slim sh -ec 'apt-get update -qq && apt-get install -y -qq osmium-tool && osmium extract -b 108.17,16.02,108.25,16.11 -s complete_ways /data/vietnam.osm.pbf -o /data/danang.osm.pbf'
  if ($LASTEXITCODE -ne 0) { throw 'Da Nang OSM extraction failed' }
}
$image='ghcr.io/project-osrm/osrm-backend:v5.27.1'
docker run --rm --memory=$Memory --memory-swap=$MemorySwap --cpus=2 -v "${data}:/data" $image osrm-extract -t $Threads -p /opt/car.lua "/data/$Dataset.osm.pbf"
if ($LASTEXITCODE -ne 0) { throw 'OSRM extract failed' }
docker run --rm --memory=$Memory --memory-swap=$MemorySwap --cpus=2 -v "${data}:/data" $image osrm-partition -t $Threads "/data/$Dataset.osrm"
if ($LASTEXITCODE -ne 0) { throw 'OSRM partition failed' }
docker run --rm --memory=$Memory --memory-swap=$MemorySwap --cpus=2 -v "${data}:/data" $image osrm-customize -t $Threads "/data/$Dataset.osrm"
if ($LASTEXITCODE -ne 0) { throw 'OSRM customize failed' }
Write-Host 'OSRM data ready. Restart the osrm service.'
