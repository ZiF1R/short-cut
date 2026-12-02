"""Add a Global Volume (URP post-processing) to game scenes and fix camera
colors to the banner background (#080c10).

- Inserts a "Global Volume" GameObject (Transform + Volume component
  referencing Assets/Settings/DefaultVolumeProfile.asset) into every level
  scene and the main menu scene. Idempotent.
- Enables post-processing on the MainMenu camera and sets its clear color.
- Sets the level camera prefab clear color.

Run:  python add_volume.py
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROFILE_GUID = '3f9215ea0144899419cfbc0957140d3f'
VOLUME_SCRIPT_GUID = '172515602e62fb746b5d573b38a5fe58'
DARK = '{r: 0.03137255, g: 0.047058824, b: 0.0627450975, a: 1}'

VOLUME_DOCS = '''--- !u!1 &{gid}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tid}}}
  - component: {{fileID: {vid}}}
  m_Layer: 0
  m_Name: Global Volume
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{tid}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {gid}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 0}}
  m_RootOrder: {root_order}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!114 &{vid}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {gid}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}
  m_Name:
  m_EditorClassIdentifier:
  m_IsGlobal: 1
  priority: 0
  blendDistance: 0
  weight: 1
  m_SharedProfile: {{fileID: 11400000, guid: {profile}, type: 2}}
'''


def has_volume(raw):
    return VOLUME_SCRIPT_GUID in raw


def add_volume(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    if has_volume(raw):
        return False
    gid, tid, vid = -910000001, -910000002, -910000003
    roots = re.findall(r'(?m)^  - \{fileID: (-?\d+)\}$',
                       raw[raw.index('SceneRoots:'):]) if 'SceneRoots:' in raw else []
    docs = VOLUME_DOCS.format(gid=gid, tid=tid, vid=vid, script=VOLUME_SCRIPT_GUID,
                              profile=PROFILE_GUID, root_order=len(roots))
    marker = '--- !u!1660057539 &9223372036854775807'
    if marker in raw:
        i = raw.index(marker)
        out = raw[:i] + docs + raw[i:]
    else:
        if not out.endswith('\n'):
            pass
        out = raw + '\n' + docs
        return False  # no SceneRoots: cannot attach safely
    # register the new root object in SceneRoots
    m = re.search(r'(?m)^(SceneRoots:\n(?:  .*\n)+)', out)
    block = m.group(1)
    new_block = block.replace('  m_Roots:\n', '  m_Roots:\n  - {fileID: %d}\n' % gid)
    out = out.replace(block, new_block, 1)
    tmp = path + '.new'
    open(tmp, 'w', encoding='utf-8', newline='\n').write(out)
    os.replace(tmp, path)
    return True


def main():
    scenes = sorted(glob.glob(os.path.join(ROOT, 'Assets', 'Scenes', 'Levels', '*.unity')))
    scenes.append(os.path.join(ROOT, 'Assets', 'Scenes', 'MainMenu.unity'))
    for s in scenes:
        changed = add_volume(s)
        print('%-24s %s' % (os.path.basename(s), 'volume added' if changed else 'skipped'))

    # MainMenu camera: enable post-processing + dark clear color
    mm = os.path.join(ROOT, 'Assets', 'Scenes', 'MainMenu.unity')
    raw = open(mm, encoding='utf-8', errors='replace').read()
    raw2 = raw.replace('m_RenderPostProcessing: 0', 'm_RenderPostProcessing: 1')
    raw2 = raw2.replace('m_BackGroundColor: {r: 0.19215687, g: 0.3019608, b: 0.4745098, a: 0}',
                        'm_BackGroundColor: ' + DARK)
    if raw2 != raw:
        open(mm, 'w', encoding='utf-8', newline='\n').write(raw2)
        print('MainMenu camera updated')

    # level camera prefab: dark clear color
    cam = os.path.join(ROOT, 'Assets', '_Game', 'Prefabs', 'Main Camera.prefab')
    raw = open(cam, encoding='utf-8', errors='replace').read()
    raw2 = re.sub(r'm_BackGroundColor: \{[^}]*\}', 'm_BackGroundColor: ' + DARK, raw, count=1)
    if raw2 != raw:
        open(cam, 'w', encoding='utf-8', newline='\n').write(raw2)
        print('Main Camera prefab color updated')


if __name__ == '__main__':
    main()
