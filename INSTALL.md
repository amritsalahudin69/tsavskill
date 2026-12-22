# Install TSAVSkill Modular v2.1.0

Install the full 12-skill sibling set project-locally. Do not copy the package
to a global skill directory, overwrite unrelated skills, or copy project state.
The optional Production Core requires Python 3.10+ and uses only the standard
library; ordinary instruction-based production does not require Python.

## Windows — PowerShell

Run from the target project root. Set `$src` to the extracted release root.
The script stops before copying if any skill name conflicts:

```powershell
$src = 'C:\path\to\TSAVSkill_Modular_v2.1.0'
$source = Join-Path $src '.github\skills'
$dest = Join-Path (Get-Location) '.github\skills'
$skills = @(Get-ChildItem -LiteralPath $source -Directory)
if ($skills.Count -ne 12) { throw "Expected 12 skills; found $($skills.Count)" }
$conflicts = @($skills | Where-Object { Test-Path (Join-Path $dest $_.Name) })
if ($conflicts.Count -gt 0) {
  $conflicts | ForEach-Object { Write-Error "Conflict: $($_.Name)" }
  throw 'Back up and resolve skill conflicts before installing.'
}
New-Item -ItemType Directory -Path $dest -Force | Out-Null
foreach ($skill in $skills) {
  Copy-Item -LiteralPath $skill.FullName -Destination $dest -Recurse -ErrorAction Stop
}
```

## WSL — Bash

Run from the target project root; set `SRC` to the extracted release root:

```bash
SRC="/path/to/TSAVSkill_Modular_v2.1.0"
SOURCE="$SRC/.github/skills"
DEST=".github/skills"

count=$(find "$SOURCE" -mindepth 1 -maxdepth 1 -type d | wc -l)
[ "$count" -eq 12 ] || { echo "Expected 12 skills; found $count" >&2; exit 1; }
mkdir -p "$DEST"
for skill in "$SOURCE"/*/; do
  name=$(basename "$skill")
  if [ -e "$DEST/$name" ]; then
    echo "Conflict: $DEST/$name; back up and resolve before copying" >&2
    exit 1
  fi
done
for skill in "$SOURCE"/*/; do cp -a "$skill" "$DEST/"; done
```

Both procedures copy nested references, scripts, and the `scene-production`
Production Core. Project-local metadata in `.tsa/tsavskill/` is not part of the
skill package and must not be copied from another project.

## Verify install and discovery

From the target project root, verify the full 12-name project skill inventory:

```powershell
copilot skill list --json
```

For supported interactive hosts, `/skills reload` followed by `/skills list`
may also be available. Discovery is host/version-specific; confirm all 12 names
in the actual target project. The v2.1.0 package was checked with Copilot CLI
1.0.129; this does not certify other hosts.

Optional Production Core checks:

```powershell
python --version
python .github\skills\scene-production\production_core\cli.py --help
python -m unittest discover -s .github\skills\scene-production\production_core\tests -v
```

Python 3.10+ is required only when using the optional core or its tests.
There are no third-party Python dependencies. Use the regular project prompt
with `scene-production` for routine scene work; manual JSON or CLI use is not
required.

## Upgrade and rollback

Before upgrading, back up the 12 existing skill directories outside discovery
paths. Review each conflict, then replace the complete TSAVSkill-owned set as a
single version; do not merge skill versions. Leave unrelated skills untouched.
Rollback to v2.0.0 by restoring the complete v2.0.0 skill backup. Keep
`.tsa/tsavskill/` project data in place; it is separate from installed skills.

Run `python tests/check_release.py` for legacy structural checks and the
Production Core unittest command above for core regressions. These checks do
not replace real runtime, visual, motion, or delivery evidence for a new scene.
