"""Helper invoked by GitHub Actions / WSL2 / Docker before `buildozer android debug`.
Patches Buildozer's -rc build-tools regex bug and p4a's outdated pygame 2.1.0 / pymunk 6.0.0 recipes
without modifying any Cosmic Birds game code or graphics.
"""

from __future__ import annotations

import glob
import pathlib
import re
import shutil
import subprocess


def patch_buildozer_rc_bug() -> None:
    import buildozer.targets.android as _ba

    p = pathlib.Path(_ba.__file__)
    src = p.read_text(encoding="utf-8")
    if "SKIP_RC_PATCH" not in src:
        src, n = re.subn(
            r"(^[ \t]*)(version\s*=\s*package_name\.split\(['\"];['\"]\)\[1\])",
            r"\1\2\n\1if '-' in version or 'rc' in version.lower(): continue  # SKIP_RC_PATCH",
            src,
            count=1,
            flags=re.MULTILINE,
        )
        assert n == 1, f"Patch target not found in {p}"
        p.write_text(src, encoding="utf-8")
        print(f"[OK] Patched Buildozer -rc build-tools bug in {p}")


def patch_p4a_recipes() -> None:
    p4a_dir = pathlib.Path(".buildozer/android/platform/python-for-android")
    if not p4a_dir.exists():
        p4a_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call(
            [
                "git",
                "clone",
                "-b",
                "develop",
                "--single-branch",
                "https://github.com/kivy/python-for-android.git",
                str(p4a_dir),
            ]
        )
    else:
        subprocess.run(
            [
                "git",
                "-C",
                str(p4a_dir),
                "checkout",
                "--",
                "pythonforandroid/recipes/pygame/__init__.py",
                "pythonforandroid/recipes/cffi/__init__.py",
                "pythonforandroid/recipes/pymunk/__init__.py",
            ],
            check=False,
        )

    recipes = p4a_dir / "pythonforandroid" / "recipes"

    # 1. pygame 2.1.0 -> 2.6.1 (skip unused Cython _sdl2/_sprite/_freetype, link SIMD blitters, Clang 19 flags)
    pg_init = recipes / "pygame" / "__init__.py"
    pg_src = re.sub(
        r"version\s*=\s*['\"][0-9.]+['\"]",
        "version = '2.6.1'  # COSMIC_PG261_V2",
        pg_init.read_text(encoding="utf-8"),
        count=1,
    )
    pg_hook = """
_pg_cls = type(recipe)
_orig_pg_prebuild = _pg_cls.prebuild_arch
_orig_pg_build = _pg_cls.build_arch
_orig_pg_env = _pg_cls.get_recipe_env

def _cosmic_pg_prebuild(self, arch):
    _orig_pg_prebuild(self, arch)
    import pathlib
    bdir = pathlib.Path(self.get_build_dir(arch.arch))
    sf = bdir / 'setup.py'
    if sf.exists():
        sf.write_text(
            sf.read_text(encoding='utf-8').replace('cythonize_one(**kwargs)', 'pass  # COSMIC_SKIP_CYTHON'),
            encoding='utf-8',
        )
    setup_f = bdir / 'Setup'
    if setup_f.exists():
        out = []
        for ln in setup_f.read_text(encoding='utf-8').splitlines():
            st = ln.strip()
            if st.startswith(('_sdl2.', '_freetype', '_sprite', 'pypm', 'midi')):
                out.append('# ' + ln)
                continue
            if st.startswith('surface ') and 'simd_blitters_sse2.c' not in ln:
                extra = [f for f in ('src_c/simd_blitters_sse2.c', 'src_c/simd_blitters_avx2.c') if (bdir / f).exists()]
                if extra:
                    ln = ln.replace('surface ', 'surface ' + ' '.join(extra) + ' ', 1)
            out.append(ln)
        setup_f.write_text('\\n'.join(out) + '\\n', encoding='utf-8')

def _cosmic_pg_build(self, arch):
    import os, subprocess
    hp = self.get_recipe('hostpython3', self.ctx).python_exe
    if os.path.exists(hp):
        subprocess.check_call([hp, '-m', 'pip', 'install', '-q', '--upgrade', 'cython>=3.1', 'setuptools', 'wheel', 'cffi', 'pycparser'])
    _orig_pg_build(self, arch)

def _cosmic_pg_env(self, arch, *args, **kwargs):
    env = _orig_pg_env(self, arch, *args, **kwargs)
    # pip maps --no-build-isolation (store_false) to PIP_NO_BUILD_ISOLATION=0 -> disables isolated venv
    env['PIP_NO_BUILD_ISOLATION'] = '0'
    env['CFLAGS'] = env.get('CFLAGS', '') + ' -Wno-error=incompatible-function-pointer-types -Wno-error=int-conversion -Wno-error=implicit-function-declaration'
    return env

_pg_cls.prebuild_arch = _cosmic_pg_prebuild
_pg_cls.build_arch = _cosmic_pg_build
_pg_cls.get_recipe_env = _cosmic_pg_env
"""
    pg_init.write_text(pg_src + "\n" + pg_hook, encoding="utf-8")
    print("[OK] Patched p4a pygame recipe -> 2.6.1 (V2)")

    # 2. cffi: avoid PEP 517 isolated venv picking up Android CC
    cffi_init = recipes / "cffi" / "__init__.py"
    if cffi_init.exists():
        cffi_src = cffi_init.read_text(encoding="utf-8")
        cffi_hook = """
_cffi_cls = type(recipe)
_orig_cffi_env = _cffi_cls.get_recipe_env
def _cosmic_cffi_env(self, arch, *args, **kwargs):
    env = _orig_cffi_env(self, arch, *args, **kwargs)
    env['PIP_NO_BUILD_ISOLATION'] = '0'
    return env
_cffi_cls.get_recipe_env = _cosmic_cffi_env
"""
        cffi_init.write_text(cffi_src + "\n" + cffi_hook, encoding="utf-8")
        print("[OK] Patched p4a cffi recipe (PIP_NO_BUILD_ISOLATION=0)")

    # 3. pymunk 6.0.0 -> 6.11.1 + Clang 19 safety flags
    pm_init = recipes / "pymunk" / "__init__.py"
    pm_src = pm_init.read_text(encoding="utf-8")
    pm_src = re.sub(r"version\s*=\s*['\"][0-9.]+['\"]", "version = '6.11.1'  # COSMIC_PM611_V2", pm_src, count=1)
    pm_src = re.sub(
        r"url\s*=\s*['\"][^'\"]+['\"]",
        "url = 'https://pypi.python.org/packages/source/p/pymunk/pymunk-{version}.tar.gz'",
        pm_src,
        count=1,
    )
    pm_hook = """
_pm_cls = type(recipe)
_orig_pm_env = _pm_cls.get_recipe_env
def _cosmic_pm_env(self, arch, *args, **kwargs):
    env = _orig_pm_env(self, arch, *args, **kwargs)
    # Reuse hostpython3's installed cffi/pycparser/setuptools/wheel instead of isolated venv with Android CC
    env['PIP_NO_BUILD_ISOLATION'] = '0'
    env['CFLAGS'] = env.get('CFLAGS', '') + ' -Wno-error=incompatible-function-pointer-types -Wno-error=int-conversion -Wno-error=implicit-function-declaration'
    return env
_pm_cls.get_recipe_env = _cosmic_pm_env
"""
    pm_init.write_text(pm_src + "\n" + pm_hook, encoding="utf-8")
    print("[OK] Patched p4a pymunk recipe -> 6.11.1 (V2)")

    # 4. Enforce strict Landscape-only (sensorLandscape, zero portrait!) in AndroidManifest templates
    manifest_candidates = [
        p4a_dir / "pythonforandroid" / "bootstraps" / "sdl2" / "build" / "templates" / "AndroidManifest.tmpl.xml",
    ] + [
        pathlib.Path(m)
        for m in glob.glob(".buildozer/android/platform/build-*/dists/*/templates/AndroidManifest.tmpl.xml")
    ]
    for mf in manifest_candidates:
        if mf.exists():
            mtxt = mf.read_text(encoding="utf-8")
            mtxt_new = re.sub(
                r'android:screenOrientation="[^"]*"',
                'android:screenOrientation="sensorLandscape"',
                mtxt,
            )
            if 'android:resizeableActivity=' not in mtxt_new:
                mtxt_new = mtxt_new.replace(
                    'android:screenOrientation="sensorLandscape"',
                    'android:screenOrientation="sensorLandscape"\n                  android:resizeableActivity="false"',
                    1,
                )
            if mtxt_new != mtxt:
                mf.write_text(mtxt_new, encoding="utf-8")
                print(f"[OK] Locked sensorLandscape (no portrait) in {mf}")

    # Clear stale pygame/pymunk build dirs ONLY if not already installed into cached dist
    if not glob.glob(".buildozer/android/platform/build-*/build/python-installs/cosmicbirds/*/pygame"):
        for pat in (
            ".buildozer/android/platform/build-*/packages/pygame",
            ".buildozer/android/platform/build-*/build/other_builds/pygame",
        ):
            for d in glob.glob(pat):
                shutil.rmtree(d, ignore_errors=True)
    if not glob.glob(".buildozer/android/platform/build-*/build/python-installs/cosmicbirds/*/pymunk"):
        for pat in (
            ".buildozer/android/platform/build-*/packages/pymunk",
            ".buildozer/android/platform/build-*/build/other_builds/pymunk",
        ):
            for d in glob.glob(pat):
                shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    patch_buildozer_rc_bug()
    patch_p4a_recipes()
