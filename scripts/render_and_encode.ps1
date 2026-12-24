# Resumable Final Render & Web Video Encoding Script — The Crest Residence (VERMARE)
# Renders 240 frames (10s @ 24fps) for Desktop (1920x1080) and Mobile (720x1280) via Blender 5.3.1 EEVEE Raytracing,
# then encodes silent scrub-optimized H.264 MP4s (yuv420p, faststart, GOP=8) and exact frame-1 posters.

param(
  [int]$DesktopSamples = 28,
  [int]$MobileSamples = 20,
  [switch]$SkipMobile
)

$ErrorActionPreference = "Stop"
$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$Project = Split-Path -Parent $PSScriptRoot
$SceneBlend = Join-Path $Project "blender\crest_residence_scene.blend"
$RenderPy = Join-Path $Project "blender\render_flight.py"
$PublicMedia = Join-Path $Project "public\media"
New-Item -ItemType Directory -Force -Path $PublicMedia | Out-Null

$DesktopFrames = Join-Path $Project "blender\renders\final_desktop"
$MobileFrames  = Join-Path $Project "blender\renders\final_mobile"

Write-Host "=== [1/4] Rendering Final Desktop 1920x1080 (240 frames, resumable) ==="
& $Blender --background --factory-startup --disable-autoexec $SceneBlend --python-exit-code 1 --python $RenderPy -- `
  --mode final --camera desktop --engine BLENDER_EEVEE --width 1920 --height 1080 --samples $DesktopSamples --resume
if ($LASTEXITCODE -ne 0) { throw "Desktop final render failed" }

Write-Host "=== [2/4] Encoding Desktop MP4 (H.264 yuv420p faststart GOP=8) + Poster ==="
$DesktopMp4 = Join-Path $PublicMedia "flight-desktop.mp4"
$DesktopPoster = Join-Path $PublicMedia "flight-desktop-poster.jpg"
ffmpeg -y -framerate 24 -i "$DesktopFrames\frame_%04d.png" `
  -an -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -g 8 -keyint_min 8 -sc_threshold 0 -bf 0 `
  -movflags +faststart "$DesktopMp4"
if ($LASTEXITCODE -ne 0) { throw "Desktop FFmpeg encode failed" }
ffmpeg -y -i "$DesktopFrames\frame_0001.png" -q:v 3 "$DesktopPoster"
if ($LASTEXITCODE -ne 0) { throw "Desktop poster encode failed" }

if (-not $SkipMobile) {
  Write-Host "=== [3/4] Rendering Final Mobile 720x1280 (240 frames, resumable) ==="
  & $Blender --background --factory-startup --disable-autoexec $SceneBlend --python-exit-code 1 --python $RenderPy -- `
    --mode final --camera mobile --engine BLENDER_EEVEE --width 720 --height 1280 --samples $MobileSamples --resume
  if ($LASTEXITCODE -ne 0) { throw "Mobile final render failed" }

  Write-Host "=== [4/4] Encoding Mobile MP4 (H.264 yuv420p faststart GOP=8) + Poster ==="
  $MobileMp4 = Join-Path $PublicMedia "flight-mobile.mp4"
  $MobilePoster = Join-Path $PublicMedia "flight-mobile-poster.jpg"
  ffmpeg -y -framerate 24 -i "$MobileFrames\frame_%04d.png" `
    -an -c:v libx264 -crf 21 -preset medium -pix_fmt yuv420p -g 8 -keyint_min 8 -sc_threshold 0 -bf 0 `
    -movflags +faststart "$MobileMp4"
  if ($LASTEXITCODE -ne 0) { throw "Mobile FFmpeg encode failed" }
  ffmpeg -y -i "$MobileFrames\frame_0001.png" -q:v 3 "$MobilePoster"
  if ($LASTEXITCODE -ne 0) { throw "Mobile poster encode failed" }
}

Write-Host "=== [DONE] Encoded Media Summary ==="
Get-ChildItem $PublicMedia -Filter "flight-*" | Select-Object Name, @{N="SizeMB";E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
