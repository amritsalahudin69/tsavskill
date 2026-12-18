"""Static release checks; never asserts native agent or browser behavior."""
from pathlib import Path
import subprocess, sys, json, hashlib
ROOT=Path(__file__).resolve().parents[1]
SK=ROOT/'.github/skills'
EXPECTED=set('vskills scene-production scene-prodhtml vidbrick vidclay vidcomic vidlowpoly vidmindi vidpaper vidpixel vidps2 vidriso'.split())
FIXTURES={'tests/fixtures/cross-style-mountain-bridge/miniature-diorama/index.html': 'threejs', 'tests/fixtures/cross-style-mountain-bridge/retro-ps2/index.html': 'threejs', 'tests/fixtures/vidbrick-construction-yard/index.html': 'threejs', 'tests/fixtures/vidclay-garden-delivery/index.html': 'threejs', 'tests/fixtures/vidcomic-city-delivery/index.html': 'canvas2d', 'tests/fixtures/vidlowpoly-mountain-cablecar/index.html': 'threejs', 'tests/fixtures/vidmindi-lunar-outpost/index.html': 'threejs', 'tests/fixtures/vidmindi-miniature-railway/index.html': 'threejs', 'tests/fixtures/vidpaper-forest-crossing/index.html': 'canvas2d', 'tests/fixtures/vidpixel-river-crossing/index.html': 'canvas2d', 'tests/fixtures/vidps2-retro-garage/index.html': 'threejs', 'tests/fixtures/vidriso-lighthouse-signal/index.html': 'canvas2d'}
assert {p.parent.name for p in SK.glob('*/SKILL.md')} == EXPECTED
for name in EXPECTED:
    assert ('name: '+name+'\n') in (SK/name/'SKILL.md').read_text(encoding='utf-8')
for f in ('html-threejs-workflow.md','html-canvas2d-workflow.md'):
    assert (SK/'scene-prodhtml/references'/f).is_file()
    assert ('../../scene-prodhtml/references/'+f) in (SK/'scene-production/references'/f).read_text(encoding='utf-8')
rows=[]
for path,renderer in FIXTURES.items():
    results=[]
    for backend in ('scene-production','scene-prodhtml'):
        p=subprocess.run([sys.executable,str(SK/backend/'scripts/validate_scene.py'),'--renderer',renderer,str(ROOT/path)],capture_output=True,text=True,encoding='utf-8')
        results.append((p.returncode,p.stdout,p.stderr))
        rows.append(dict(path=path,backend=backend,returncode=p.returncode,output=p.stdout,stderr=p.stderr))
    assert results[0]==results[1] and results[0][0]==0, path
# negative CLI parity, not engine-routing evidence
for path in ('missing-file.html',):
    results=[]
    for backend in ('scene-production','scene-prodhtml'):
        p=subprocess.run([sys.executable,str(SK/backend/'scripts/validate_scene.py'),'--renderer','canvas2d',str(ROOT/path)],capture_output=True,text=True,encoding='utf-8')
        results.append((p.returncode,p.stdout,p.stderr))
    assert results[0]==results[1] and results[0][0]!=0
print(json.dumps(dict(skill_count=len(EXPECTED),fixture_checks=rows,negative_cli_parity='PASS',native_discovery='NOT_TESTED',routing='NOT_TESTED',browser_runtime='NOT_TESTED'),indent=2))
