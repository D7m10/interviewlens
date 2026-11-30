# Windows TTS helper for eval/make_cases.py (OneCore voices via WinRT; works in Windows PowerShell 5.1).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tts_windows.ps1 -Jobs jobs.json
# jobs.json: [{"text": "...", "voice": "Naayf", "out": "C:\\...\\001.wav", "rate": 1.0}, ...]
param([Parameter(Mandatory = $true)][string]$Jobs)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-WinRt($op, [Type]$type) {
    $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))
    $null = $t.Wait(-1)
    return $t.Result
}
$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$voices = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
$items = Get-Content -Raw -Encoding UTF8 $Jobs | ConvertFrom-Json
foreach ($it in $items) {
    $v = $voices | Where-Object { $_.DisplayName -match $it.voice -or $_.Id -match $it.voice } | Select-Object -First 1
    if ($null -eq $v) { throw "voice not found: $($it.voice)" }
    $synth.Voice = $v
    if ($it.rate) { $synth.Options.SpeakingRate = [double]$it.rate } else { $synth.Options.SpeakingRate = 1.0 }
    $stream = Wait-WinRt ($synth.SynthesizeTextToStreamAsync([string]$it.text)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
    $in = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
    $fs = [System.IO.File]::Create([string]$it.out)
    try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() }
}
Write-Output "ok $($items.Count)"
