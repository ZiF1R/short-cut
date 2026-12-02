"""Tune runtime FX to match the banner glow.

- TracePulses in every level scene: brighter charge-cyan, fully opaque,
  more pulses spawning faster (the banner "pellet" trail).
- Player.prefab trail: charge-cyan head, teal tail, slightly longer.
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def patch_trace_pulses(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'  m_EditorClassIdentifier: Assembly-CSharp::TracePulses\n(.*?)--- !u!', raw, re.S)
    if not m:
        return False
    block = m.group(1)
    new = block
    new = re.sub(r'  color: \{[^}]*\}',
                 '  color: {r: 0.47058824, g: 1, b: 0.9803922, a: 1}', new)
    new = re.sub(r'  spawnInterval: [0-9.]+', '  spawnInterval: 0.55', new)
    new = re.sub(r'  maxPulses: \d+', '  maxPulses: 7', new)
    if new == block:
        return False
    out = raw[:m.start(1)] + new + raw[m.end(1):]
    tmp = path + '.new'
    open(tmp, 'w', encoding='utf-8', newline='\n').write(out)
    os.replace(tmp, path)
    return True


def patch_player_prefab():
    p = os.path.join(ROOT, 'Assets', '_Game', 'Prefabs', 'Player.prefab')
    raw = open(p, encoding='utf-8', errors='replace').read()
    raw2 = raw.replace('headColor: {r: 0.75, g: 0.99, b: 1, a: 0.9}',
                       'headColor: {r: 0.47058824, g: 1, b: 0.9803922, a: 1}')
    raw2 = raw2.replace('tailColor: {r: 0.15, g: 0.55, b: 0.75, a: 0}',
                        'tailColor: {r: 0.1, g: 0.62, b: 0.72, a: 0}')
    raw2 = raw2.replace('lifetime: 0.35', 'lifetime: 0.45')
    if raw2 != raw:
        open(p, 'w', encoding='utf-8', newline='\n').write(raw2)
        return True
    return False


def main():
    n = 0
    for s in sorted(glob.glob(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', '*.unity'))):
        if patch_trace_pulses(s):
            n += 1
            print(os.path.basename(s), 'pulses tuned')
    if patch_player_prefab():
        print('Player.prefab trail tuned')


if __name__ == '__main__':
    main()
