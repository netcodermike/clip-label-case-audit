param([Parameter(Mandatory, Position=0)][string]$InputPath)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Get-Report($document) {
    if ($document -isnot [System.Collections.IDictionary] -or $document.clips -isnot [array]) {
        throw 'Use a JSON object containing a clips array.'
    }
    $keys = [System.Collections.Generic.List[string]]::new()
    $labels = [System.Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    foreach ($clip in $document.clips) {
        if ($clip -isnot [System.Collections.IDictionary] -or $clip.filename -isnot [string] -or
            $clip.source -isnot [string] -or [string]::IsNullOrWhiteSpace($clip.source) -or
            $clip.filename -match '[/\\\x00-\x1f]') {
            throw 'Each clip requires a plain filename and a nonblank source label.'
        }
        $filename = $clip.filename.Trim()
        $split = $filename.LastIndexOf('.')
        if ($split -lt 1) {
            throw "Clip '$filename' requires an audio extension."
        }
        $extension = $filename.Substring($split + 1).ToLowerInvariant()
        if ($extension -cnotin @('wav','flac','aif','aiff','mp3')) {
            throw "Unsupported audio extension for '$filename'."
        }
        $stem = $filename.Substring(0,$split).Normalize([Text.NormalizationForm]::FormKC).ToLowerInvariant()
        $stem = [regex]::Replace($stem, '[^\p{L}\p{Nd}]+', '-').Trim('-')
        if ($stem.Length -eq 0) {
            throw "Clip '$filename' has an empty normalized label."
        }
        $key = $stem + '.' + $extension
        if (!$labels.ContainsKey($key)) {
            $labels[$key] = [System.Collections.Generic.List[object]]::new()
            $keys.Add($key)
        }
        $labels[$key].Add([ordered]@{ source=$clip.source; filename=$clip.filename })
    }
    $rows = [System.Collections.Generic.List[object]]::new()
    $affected = 0
    $collisions = 0
    foreach ($key in $keys) {
        $members = $labels[$key]
        if ($members.Count -gt 1) { $collisions++; $affected += $members.Count }
        $rows.Add([ordered]@{ label=$key; isCollision=$members.Count -gt 1; clips=$members.ToArray() })
    }
    return [ordered]@{ clipsInCollisions=$affected; clipCount=$document.clips.Count; collisionCount=$collisions; labels=$rows.ToArray() }
}

try {
    $document = Get-Content -LiteralPath $InputPath -Raw | ConvertFrom-Json -AsHashtable -NoEnumerate
    Get-Report $document | ConvertTo-Json -Depth 12 -Compress
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 2
}
