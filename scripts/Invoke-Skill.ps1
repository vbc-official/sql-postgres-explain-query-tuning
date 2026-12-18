<#
.SYNOPSIS
PowerShell runner for standalone skill repository sql-postgres-explain-query-tuning.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/sql-postgres-explain-query-tuning'
)

$ErrorActionPreference = 'Stop'
$SkillId = '052'
$SkillSlug = 'sql-postgres-explain-query-tuning'
$RepoUrl = 'https://github.com/vbc-official/sql-postgres-explain-query-tuning.git'

$RequiredInputs = @(
    @{ Field = 'Target SQL Query'; Detail = 'Parameterized query text with representative bind values.' },
    @{ Field = 'EXPLAIN Output'; Detail = 'Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOSE) from production-like data volume.' },
    @{ Field = 'Table & Index Definitions'; Detail = 'Output of \d+ table_name including row counts, indexes, and extended statistics.' },
    @{ Field = 'Session Settings'; Detail = 'work_mem, random_page_cost, effective_cache_size, and max_parallel_workers_per_gather.' }
)
$Checklist = @(
    'Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas.',
    'Rewritten SARGable SQL query or keyset pagination refactor.',
    'Targeted ANALYZE / CREATE STATISTICS or index DDL recommendations.',
    'Verification test across both small and large tenant parameter values.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS)'
            Category = 'Database & SQL Engineering'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
