# Resumable Final Render & Web Video Encoding Script — The Crest Residence (VERMARE v2)
# Preserves v1 (`blender/renders/`, `scripts/render_and_encode.ps1`) untouched.
# Renders 240 frames (10s @ 24fps) for Desktop (1920x1080) and Mobile (720x1280) via Blender 5.3.1,
# encodes scrub-optimized silent H.264 MP4s (yuv420p, faststart, exact GOP=8, zero B-frames for instant reverse scrub),
# and extracts exact Frame 1 posters directly from the new render.

param(
  [ValidateSet("BLENDER_EEVEE", "CYCLES")]
  [string]$Engine = "BLENDER_EEVEE",
  [int]$DesktopSamples = 36,
  [int]$MobileSamples = 28,
  [int]$DesktopCrf = 22,
  [int]$MobileCrf = 23,
  [int]$Gop = 8,
  [switch]$SkipRender,
  [switch]$SkipMobile
)

$ErrorActionPreference = "Stop"
$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$Project = Split-Path -Parent $PSScriptRoot
$SceneBlend = Join-Path $Project "blender\crest_residence_scene_v2.blend"
$RenderPy = Join-Path $Project "blender\render_v2.py"
$PublicMedia = Join-Path $Project "public\media"
New-Item -ItemType Directory -Force -Path $PublicMedia | Out-Null

$DesktopFrames = Join-Path $Project "blender\renders_v2\final_desktop"
$MobileFrames  = Join-Path $Project "blender\renders_v2\final_mobile"

if (-not $SkipRender) {
  Write-Host "=== [1/4] Rendering v2 Final Desktop 1920x1080 (240 frames, $Engine, samples=$DesktopSamples, resumable) ==="
  & $Blender --background --factory-startup --disable-autoexec $SceneBlend --python-exit-code 1 --python $RenderPy -- `
    --mode final --camera desktop --engine $Engine --width 1920 --height 1080 --samples $DesktopSamples --resume
  if ($LASTEXITCODE -ne 0) { throw "Desktop v2 final render failed" }
}

Write-Host "=== [2/4] Encoding v2 Desktop 1920x1080 MP4 (CRF=$DesktopCrf, GOP=$Gop) + Exact Frame 1 Poster ==="
$DesktopMp4 = Join-Path $PublicMedia "flight-desktop.mp4"
$DesktopPoster = Join-Path $PublicMedia "flight-desktop-poster.jpg"
ffmpeg -loglevel error -y -framerate 24 -i "$DesktopFrames\frame_%04d.png" `
  -an -c:v libx264 -crf $DesktopCrf -preset medium -pix_fmt yuv420p -g $Gop -keyint_min $Gop -sc_threshold 0 -bf 0 `
  -movflags +faststart "$DesktopMp4"
if ($LASTEXITCODE -ne 0) { throw "Desktop v2 FFmpeg encode failed" }
ffmpeg -loglevel error -y -i "$DesktopFrames\frame_0001.png" -q:v 2 "$DesktopPoster"
if ($LASTEXITCODE -ne 0) { throw "Desktop v2 poster encode failed" }

if (-not $SkipMobile) {
  if (-not $SkipRender) {
    Write-Host "=== [3/4] Rendering v2 Final Mobile 720x1280 (240 frames, $Engine, samples=$MobileSamples, resumable) ==="
    & $Blender --background --factory-startup --disable-autoexec $SceneBlend --python-exit-code 1 --python $RenderPy -- `
      --mode final --camera mobile --engine $Engine --width 720 --height 1280 --samples $MobileSamples --resume
    if ($LASTEXITCODE -ne 0) { throw "Mobile v2 final render failed" }
  }

  Write-Host "=== [4/4] Encoding v2 Mobile 720x1280 MP4 (CRF=$MobileCrf, GOP=$Gop) + Exact Frame 1 Poster ==="
  $MobileMp4 = Join-Path $PublicMedia "flight-mobile.mp4"
  $MobilePoster = Join-Path $PublicMedia "flight-mobile-poster.jpg"
  ffmpeg -loglevel error -y -framerate 24 -i "$MobileFrames\frame_%04d.png" `
    -an -c:v libx264 -crf $MobileCrf -preset medium -pix_fmt yuv420p -g $Gop -keyint_min $Gop -sc_threshold 0 -bf 0 `
    -movflags +faststart "$MobileMp4"
  if ($LASTEXITCODE -ne 0) { throw "Mobile v2 FFmpeg encode failed" }
  ffmpeg -loglevel error -y -i "$MobileFrames\frame_0001.png" -q:v 2 "$MobilePoster"
  if ($LASTEXITCODE -ne 0) { throw "Mobile v2 poster encode failed" }
}

Write-Host "=== [DONE] v2 Encoded Media Summary ==="
Get-ChildItem $PublicMedia -Filter "flight-*" | Select-Object Name, @{N="SizeMB";E={[math]::Round($_.Length/1MB,2)}} | Format-Table -AutoSize
