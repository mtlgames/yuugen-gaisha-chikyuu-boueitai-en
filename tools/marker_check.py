"""Rebuild the ID disc, cold boot the measured screens and run boxes.py."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import subprocess
import sys

import build
import marker
import widths

ROOT = build.ROOT
OUT = marker.OUT
ROM = build.OUT.with_stem(build.OUT.stem+'_marker')
WARP = 'tools/debug/warp.lua'
TRACE = 'tools/debug/boxes.lua'

# name: frames or (scene, frames, additional pad steps, intermediate shots)
ROUTES = {
    'title_extras': 1600, 'title_load': 1800, 'extras_movie': 2100,
    'name_entry': 1800, 'logos_desktop': 1800, 'logos_mail': 2200,
    'logos_mail_open': 2500, 'logos_schedule': 2200,
    'logos_database_vehicle': 2600, 'logos_activity_plan': 1800,
    'logos_activity_confirm': 2100, 'dialogue_story': 1800,
    'lineup_summary': ('lineup_summary', 2500, '600 triangle', ''),
    'dialogue_choice': 1800, 'tv_news': 1800, 'newspaper': 1800,
    'schematic': 1800, 'battle_safe': 1800, 'battle_formation_m07': 2400,
    'battle_loadout': 2800, 'battle_map_m01': 3000, 'battle_action_m01': 4000,
    'event_1_1_d6a8': 1800, 'event_0_0_27e8': 1800, 'event_2_2_9ff4': 1800,
    'event_5_6_928': 2050, 'event_21_21_b978': 1800, 'event_20_20_9250': 1800,
    'bio': ('logos_database_status', 2320, '300 left', ''),
    'name': ('name_entry', 2150, '500 circle 40 start', ''),
    'lower': ('name_entry', 2310, '500 r1 40 r1 40 circle 40 circle 40 start 120 circle', '1970'),
    'save': ('logos_system_saveload', 2500, '300 circle 300 circle', '2300,2440'),
    'week': ('logos_schedule', 3150, '320 circle 140 circle 250 circle', '2700'),
    'venue': ('logos_activity_plan', 2350, '40 circle 34 circle 34 down 34 circle 34 circle 34 down 34 circle '
              '34 down 34 circle 34 down 34 circle', ''),
    'stock': ('logos_equip_dev', 1850, '', ''),
    'part': ('battle_loadout', 3400, '400 circle 140 down 34 down 34 down 34 circle', '2700'),
    'brief': ('battle_loadout', 2900, '400 down 36 down 36 circle 200 circle', ''),
    'tip': ('battle_action_m01', 4150, '1400 down 26 down 26 down 26 circle', ''),
    'viewer': 2300, 'titleText': 2300, 'smoke': 0,
}


def run(*args):
    return subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=ROOT, check=True)


def capture(name, digest):
    folder = OUT/name
    folder.mkdir(parents=True, exist_ok=True)
    args = ['tools/skill.py', 'emu.py', ROM.with_suffix('.cue'), '--out', folder]
    route = ROUTES[name]
    shots = ['final.png']
    if name == 'smoke':
        args += ['--route', 'tools/routes/boot.txt', '--smoke']
    elif name in ('viewer', 'titleText'):
        args += ['--script', 'tools/debug/viewer.lua', '--frames', str(route), '--debugger']
        if name == 'viewer':
            args += ['--var', 'TO_ID=0']
            shots.extend(['b01_0000_p1.png', 'b01_0000_p2.png'])
        else:
            args += ['--var', 'TABLE_ADDR=0x800991A8', '--var', 'FROM_ID=2', '--var', 'TO_ID=2']
            shots.append('t800991A8_0002_p1.png')
    else:
        scene, frames, steps, times = (name, route, '', '') if isinstance(route, int) else route
        args += ['--script', WARP, '--script', TRACE, '--debugger', '--smoke',
                 '--var', f"SCENE='{scene}'", '--frames', str(frames)]
        if steps:
            seq = iter(steps.split())
            extra = ','.join(f"{{'-',{n}}},{{'{button}',8}}" for n, button in zip(seq, seq))
            args += ['--var', 'EXTRA={'+extra+'}']
        if name in ('stock', 'part'):
            args += ['--var', 'STOCK=1']
        if times:
            args += ['--shots', times]
            shots.extend(f'f{int(t):06d}.png' for t in times.split(','))
    key = sha256((digest+str(args)).encode()).hexdigest()
    cache = folder/'proof.txt'

    def proof():
        return key + ''.join(sha256((folder/s).read_bytes()).hexdigest() for s in shots)

    if cache.exists() and all((folder/s).is_file() for s in shots) and cache.read_text() == proof():
        return
    for s in shots:
        (folder/s).unlink(missing_ok=True)
    run(*args)
    log = (folder/'log.txt').read_text(encoding='utf8')
    if name in ('viewer', 'titleText') and 'VIEWER_DONE blk=1 shown=1' not in log:
        raise ValueError('Viewer did not reach the end of both pages')
    if name not in ('viewer', 'titleText', 'smoke') and 'WARP ' not in log:
        raise ValueError(f'Warp missed {name}')
    cache.write_text(proof())


def main():
    run('tools/build.py', '--marker')
    h = sha256()
    for path in (ROM, ROOT/WARP, ROOT/TRACE, ROOT/'tools/debug/viewer.lua', ROOT/'tools/routes/boot.txt'):
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(1024*1024), b''):
                h.update(chunk)
    digest = h.hexdigest()
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda name: capture(name, digest), ROUTES))
    print(f'{len(ROUTES)} marker routes verified')
    widths.check(OUT)
    run('tools/skill.py', 'boxes.py', OUT/'text.tsv', 'docs/boxes.tsv')


if __name__ == '__main__':
    main()
