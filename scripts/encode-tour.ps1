# Run from the repository root after rendering all Blender frames.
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
    Copy-Item -LiteralPath $frame -Destination "$dest/$($stop.id).jpg"
}
$filter = "hqdn3d=1.2:1.0:1.7:1.5"
# Short closed GOPs keep reverse scroll and room selection responsive.
ffmpeg -v error -y -framerate $config.fps -start_number 1 -i "$src/%04d.jpg" -frames:v $config.frames `
    -vf $filter -c:v libx264 -preset medium -crf 19 -g 10 -keyint_min 10 -sc_threshold 0 -bf 2 -pix_fmt yuv420p `
    -movflags +faststart -an "$dest/route.mp4"
if ($LASTEXITCODE -ne 0) { throw 'Video encoding failed' }
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of default=nw=1 "$dest/route.mp4"
# Portrait: pre-crop about the same focus track as the CSS object-position.
# FFmpeg numbers its frames from zero. The tour manifests start at one.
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
ffmpeg -v error -y -framerate $config.fps -start_number 1 -i "$src/%04d.jpg" -frames:v $config.frames `
    -vf "$crop,$filter" -c:v libx264 -preset medium -crf 20 -g 8 -keyint_min 8 -sc_threshold 0 -bf 2 -pix_fmt yuv420p `
    -movflags +faststart -an "$dest/portrait.mp4"
if ($LASTEXITCODE -ne 0) { throw 'Portrait encoding failed' }
$photos = Join-Path (Split-Path -Path $src -Parent) 'gallery'
New-Item -ItemType Directory -Force -Path "$dest/gallery" | Out-Null
foreach ($stop in ($config.chapters | Select-Object -Skip 2)) {
    $filename = Join-Path $photos ($stop.id + '.jpg')
    Copy-Item -LiteralPath $filename -Destination "$dest/gallery/$($stop.id).jpg"
}
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of default=nw=1 "$dest/portrait.mp4"
