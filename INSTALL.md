# Install TSAVSkill Modular 2.0.0

Use the official TSAVSkill repository or its stable release archive. Install all 12 sibling directories together. Copying files alone does not prove native agent discovery. External execution/buildcharacter/VIDSOFT are not bundled.

## Windows PowerShell — isolated project

Set `$src` to the cloned repository or extracted release directory. Run from the target project root:

```powershell
$src = 'C:\path\to\tsavskill-main'
$dest = Join-Path (Get-Location) '.github\skills'
$names = @(Get-ChildItem -LiteralPath (Join-Path $src '.github\skills') -Directory)
if ($names.Count -ne 12) { throw 'Expected 12 source skills' }
foreach ($n in $names) {
  if (Test-Path (Join-Path $dest $n.Name)) { throw "Conflict: $($n.Name); stop before copying" }
}
New-Item -ItemType Directory -Path $dest -Force | Out-Null
foreach ($n in $names) { Copy-Item -LiteralPath $n.FullName -Destination $dest -Recurse -ErrorAction Stop }
Get-ChildItem -LiteralPath $dest -Recurse -Filter SKILL.md | Select-Object FullName
```

For Copilot use the host's documented project skill discovery/reload commands (check your installed version/help). Start a fresh session in the target root; verify all 12 names and both nested backend references plus canonical and legacy validator. Other agents may use a different discovery directory: copy the full sibling tree to its supported project skill directory and verify actual discovery in that host. Native slash aliases are not guaranteed.

From the repository root, run `python tests/check_release.py`. This checks skill structure and static validator CLI behavior only, not agent discovery or runtime. For browser work use the actual backend's run instructions and inspect output manually. For an existing project, back up the 12 named directories outside discovery paths before an upgrade; review conflicts and never merge versions silently. Roll back by restoring that backup and removing only newly introduced skill directories. Do not change unrelated skills.
