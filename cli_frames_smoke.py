"""Run against a SITL build with USE_OSD and USE_OSD_PROFILES enabled."""
from pathlib import Path
import re
import subprocess
import sys

binary = Path(sys.argv[1]).resolve()
directory = Path(sys.argv[2]).resolve()
directory.mkdir(parents=True, exist_ok=True)

def run(name, commands):
    script = directory / (name + '.txt')
    script.write_text(commands + '\n')
    p = subprocess.run([str(binary), '--config', str(script)], cwd=directory,
                       capture_output=True, text=True, timeout=30)
    (directory / (name + '.log')).write_text(p.stdout + p.stderr)
    assert p.returncode == 0, (name, p.stderr[-2000:])
    return p.stdout

def masks(text):
    return {(int(i), int(w)): int(v) for i,w,v in
            re.findall(r'^osdpage mask (\d+) (\d+) (\d+)\s*$', text, re.M)}

setup = ['defaults nosave', 'set osd_page_count = 255', 'set osd_page = 255',
         'set osd_page_aux = 4']
setup += [f'osdpage set {p} 0 {int(p % 2 == 1)}' for p in range(1,256)]
setup += [f'osdpage frame {p} {p%8} {p%3} {2+p%20} 4' for p in range(1,256)]
setup += ['osdpage copy 254 1', 'osdpage', 'save']
initial = run('initial', '\n'.join(setup))
assert '###ERROR' not in initial
expected = masks(initial)
assert len(expected) > 600
for word in range(8):
    assert expected[0, word] == 0x55555555, (word, expected[0,word])

loaded = run('reload', 'get osd_page\nosdpage\nsave')
assert masks(loaded) == expected
for setting, value in [('osd_page',255), ('osd_page_count',255), ('osd_page_aux',4)]:
    assert re.search(rf'^{setting} = {value}$', loaded, re.M)

bad = ['osdpage set 0 0 1', 'osdpage set 256 0 1', 'osdpage set 1 999 1',
       'osdpage set 1 0 2', 'osdpage set 1 0', 'osdpage set 1 0 1 extra',
       'osdpage set -1 0 1', 'osdpage mask 0 8 1',
       'osdpage mask 0 7 2147483648', 'osdpage mask 0 0 4294967296',
       'osdpage copy 1 0', 'osdpage copy 1 4']
rejected = run('reject', '\n'.join(bad + ['osdpage', 'save']))
assert rejected.count('###ERROR') == len(bad), rejected[-1000:]
assert masks(rejected) == expected

diff = run('diff', 'diff all')
diff = diff[diff.index('# version'):]
restore = '\n'.join(line for line in diff.splitlines()
                    if line and not line.startswith(('#', '[')))
restored = run('restore', restore)
assert '###ERROR' not in restored
verified = run('verify', 'get osd_page\nosdpage\nsave')
assert masks(verified) == expected
assert re.search(r'^osd_page = 255$', verified, re.M)
expected_frames = sorted(re.findall(r'^osdpage frame .+$', initial, re.M))
assert len(expected_frames)==255
assert sorted(re.findall(r'^osdpage frame .+$', loaded, re.M))==expected_frames
assert sorted(re.findall(r'^osdpage frame .+$', verified, re.M))==expected_frames
print('PASS: independent rectangles and all 255 pages, CLI bounds, save/reload, and diff all restore')
