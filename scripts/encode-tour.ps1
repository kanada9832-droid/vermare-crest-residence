# Run from the repository root after rendering all Blender frames.
# Encodes hardware-accelerated, zero-B-frame, single-reference H.264 MP4s for instant load and 60fps scroll scrubbing.
param([string]$Tour = 'crest-01', [string]$Renders = 'blender/renders_v4')
$ErrorActionPreference = 'Stop'
$config = Get-Content -LiteralPath "src/data/$Tour.json" -Raw -Encoding utf8 | ConvertFrom-Json
$dest = "public/media/$($config.id)"
$src = Join-Path $Renders 'master'
foreach ($f in 1..$config.frames) {
    $filename = '{0}/{1:D4}.jpg' -f $src,$f
    if (!(Test-Path -LiteralPath $filename -PathType Leaf)) { throw "Missing $filename" }
}
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($stop in $config.chapters) {
    $frame = '{0}/{1:D4}.jpg' -f $src,$stop.frame
    ffmpeg -v error -y -i $frame -vf "scale=1600:900:flags=lanczos" -q:v 4 "$dest/$($stop.id).jpg"
    if ($LASTEXITCODE -ne 0) { throw "Poster encode failed for $($stop.id)" }
}

# Desktop 1440x810: Main profile, strict TV-range yuv420p (GPU HW decode), bf=0, refs=1, GOP=10 (~7.8 MB)
$deskVf = "scale=1440:810:flags=lanczos:in_range=full:out_range=tv,hqdn3d=1.4:1.2:2.0:1.8,format=yuv420p"
ffmpeg -v error -y -framerate $config.fps -start_number 1 -i "$src/%04d.jpg" -frames:v $config.frames `
    -vf $deskVf -c:v libx264 -profile:v main -level 4.0 -preset slow -crf 27 `
    -g 10 -keyint_min 10 -sc_threshold 0 -bf 0 -refs 1 -pix_fmt yuv420p -color_range tv `
    -movflags +faststart -an "$dest/route.mp4"
if ($LASTEXITCODE -ne 0) { throw 'Desktop video encoding failed' }

# Portrait 640x720: pre-cropped focus track, Main profile, TV-range yuv420p, bf=0, refs=1, GOP=10 (~3.3 MB)
$focus = $config.focus
$expr = [string]$focus[-1][1]
for($j = $focus.Count - 2; $j -ge 0; $j--) {
    $from = $focus[$j][0] - 1
    $to = $focus[$j+1][0] - 1
    $x = $focus[$j][1]
    $dx = $focus[$j+1][1] - $x
    $t = "((n-$from)/($to-$from))"
    $expr = "if(lt(n,$to),$x+($dx)*$t*$t*(3-2*$t),$expr)"
}
$crop = "crop=960:1080:'(iw-ow)*($expr)/100':0:exact=1"
$mobVf = "$crop,scale=640:720:flags=lanczos:in_range=full:out_range=tv,hqdn3d=1.4:1.2:2.0:1.8,format=yuv420p"
ffmpeg -v error -y -framerate $config.fps -start_number 1 -i "$src/%04d.jpg" -frames:v $config.frames `
    -vf $mobVf -c:v libx264 -profile:v main -level 3.1 -preset slow -crf 27 `
    -g 10 -keyint_min 10 -sc_threshold 0 -bf 0 -refs 1 -pix_fmt yuv420p -color_range tv `
    -movflags +faststart -an "$dest/portrait.mp4"
if ($LASTEXITCODE -ne 0) { throw 'Portrait video encoding failed' }

$photos = Join-Path (Split-Path -Path $src -Parent) 'gallery'
New-Item -ItemType Directory -Force -Path "$dest/gallery" | Out-Null
foreach ($stop in ($config.chapters | Select-Object -Skip 2)) {
    $filename = Join-Path $photos ($stop.id + '.jpg')
    if (Test-Path -LiteralPath $filename) {
        Copy-Item -LiteralPath $filename -Destination "$dest/gallery/$($stop.id).jpg"
    }
}

Get-Item "$dest/route.mp4", "$dest/portrait.mp4" | Select-Object Name, @{N="SizeMB";E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
