"""Automated unit tests for Layoff OS utilities and dark-only branding."""
from __future__ import annotations

import configparser
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN_DIR = ROOT / "packages" / "layoffos-base" / "files" / "usr" / "bin"
LIB_DIR = ROOT / "packages" / "layoffos-base" / "files" / "usr" / "lib" / "layoffos"

if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))


def _load_script(name: str, path: Path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


class TestGlassUIAndControls(unittest.TestCase):
    def test_read_theme_state_is_always_dark_and_clamped(self) -> None:
        glass_ui = _load_script("glass_ui_mod", LIB_DIR / "glass_ui.py")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            (cfg / "kdeglobals").write_text(
                "[General]\nColorScheme=BreezeLight\n[MacTahoeLiquidKde]\nGlassOpacity=250\nReduceTransparency=true\n",
                encoding="utf-8",
            )
            (cfg / "kwinrc").write_text("[Round-Corners]\nSize=2\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
                state = glass_ui.read_theme_state()
                tokens = glass_ui.palette_tokens(state)
        self.assertTrue(state["dark"])
        self.assertEqual(state["opacity"], 100)
        self.assertTrue(state["reduce_transparency"])
        self.assertEqual(state["corner_radius"], 8)
        self.assertEqual(tokens["text"], "#f5f5f7")

    def test_layoffos_glass_apply_and_reset(self) -> None:
        glass = _load_script("layoffos_glass_mod", BIN_DIR / "layoffos-glass")
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
                res = glass.apply_glass_settings(
                    opacity=90,
                    reduce_transparency=False,
                    corner_radius=24,
                    minimal_menu_icons=False,
                    reconfigure=False,
                )
                self.assertEqual(
                    res,
                    {"opacity": 90, "reduce_transparency": False, "corner_radius": 24, "minimal_menu_icons": False},
                )
                cp = configparser.ConfigParser(interpolation=None)
                cp.read(Path(tmp) / "kdeglobals", encoding="utf-8")
                self.assertEqual(cp.get("MacTahoeLiquidKde", "GlassOpacity"), "90")
                self.assertEqual(cp.get("MacTahoeLiquidKde", "MinimalMenuIcons"), "false")


class TestThemeSyncAndBranding(unittest.TestCase):
    def test_theme_sync_writes_dark_configs(self) -> None:
        theme_sync = _load_script("layoffos_theme_sync_mod", BIN_DIR / "layoffos-theme-sync")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config"
            rt = Path(tmp) / "runtime"
            cfg.mkdir()
            (cfg / "kdeglobals").write_text("[General]\nColorScheme=MacTahoeLiquidKdeDark\n", encoding="utf-8")
            with (
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg), "XDG_RUNTIME_DIR": str(rt)}),
                mock.patch.object(theme_sync, "_run"),
                mock.patch.object(theme_sync.shutil, "which", return_value=None),
            ):
                theme_sync.main()

            kv = configparser.ConfigParser(interpolation=None)
            kv.read(cfg / "Kvantum" / "kvantum.kvconfig", encoding="utf-8")
            self.assertEqual(kv.get("General", "theme"), "mac-tahoe-liquid-kdeDark")
            self.assertEqual(kv.get("Applications", "mac-tahoe-liquid-kdeFinderDark"), "dolphin")

            pm = configparser.ConfigParser(interpolation=None)
            pm.read(cfg / "plasmarc", encoding="utf-8")
            self.assertEqual(pm.get("Theme", "name"), "MacTahoeLiquidKde-Dark")

            kw = configparser.ConfigParser(interpolation=None)
            kw.read(cfg / "kwinrc", encoding="utf-8")
            self.assertEqual(kw.get("org.kde.kdecoration2", "theme"), "__aurorae__svg__MacGoldenGateLiquidKde-Dark")

    def test_theme_sync_second_run_changes_nothing(self) -> None:
        """theme-sync runs on every kdeglobals write: once in sync, a run must
        not rewrite files, set gsettings or reload KWin."""
        theme_sync = _load_script("layoffos_theme_sync_mod2", BIN_DIR / "layoffos-theme-sync")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config"
            rt = Path(tmp) / "runtime"
            cfg.mkdir()
            (cfg / "kdeglobals").write_text("[General]\nColorScheme=MacTahoeLiquidKdeDark\n", encoding="utf-8")
            env = {"XDG_CONFIG_HOME": str(cfg), "XDG_RUNTIME_DIR": str(rt)}
            with (
                mock.patch.dict(os.environ, env),
                mock.patch.object(theme_sync, "_run"),
                mock.patch.object(theme_sync.shutil, "which", return_value=None),
            ):
                theme_sync.main()
            mtimes = {p: p.stat().st_mtime_ns for p in cfg.rglob("*") if p.is_file()}

            def fake_which(name: str):
                return "/usr/bin/gsettings" if name == "gsettings" else None

            def fake_run(cmd, timeout=8):
                if cmd[:2] == ["gsettings", "get"]:
                    return {
                        "color-scheme": "'prefer-dark'\n",
                        "gtk-theme": f"'{theme_sync.GTK_THEME}'\n",
                        "icon-theme": f"'{theme_sync.ICON_THEME}'\n",
                        "cursor-theme": f"'{theme_sync.CURSOR_THEME}'\n",
                    }[cmd[3]]
                return ""

            with (
                mock.patch.dict(os.environ, env),
                mock.patch.object(theme_sync, "_run", side_effect=fake_run) as run,
                mock.patch.object(theme_sync.shutil, "which", side_effect=fake_which),
                mock.patch.object(theme_sync, "kwin_reconfigure") as reconf,
            ):
                theme_sync.main()
            self.assertEqual({p: p.stat().st_mtime_ns for p in cfg.rglob("*") if p.is_file()}, mtimes)
            self.assertFalse([c for c in run.call_args_list if c.args[0][:2] == ["gsettings", "set"]])
            reconf.assert_not_called()

    def test_wallpaper_sync_only_when_needed(self) -> None:
        theme_sync = _load_script("layoffos_theme_sync_mod3", BIN_DIR / "layoffos-theme-sync")
        wp = f"file://{theme_sync.WALLPAPER}"
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            rc = cfg / "plasma-org.kde.plasma.desktop-appletsrc"
            rc.write_text(
                "[Containments][1]\nwallpaperplugin=org.layoffos.wallpaper\n\n"
                f"[Containments][1][Wallpaper][org.layoffos.wallpaper][General]\nImage={wp}\n\n"
                "[Containments][2]\nplugin=org.kde.panel\n",
                encoding="utf-8",
            )
            self.assertFalse(theme_sync._wallpaper_needs_sync(cfg, wp))
            rc.write_text(rc.read_text(encoding="utf-8").replace(wp, "file:///old/MacGoldenGate/1.jpg"), encoding="utf-8")
            self.assertTrue(theme_sync._wallpaper_needs_sync(cfg, wp))
            rc.write_text(rc.read_text(encoding="utf-8").replace("file:///old/MacGoldenGate/1.jpg", "file:///home/me/cat.jpg"), encoding="utf-8")
            self.assertFalse(theme_sync._wallpaper_needs_sync(cfg, wp))  # custom wallpaper is kept

    def test_kconfig_io_writes_safely(self) -> None:
        import kconfig_io

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "kwinrc"
            path.write_text("[Plugins]\nblurEnabled=false\nold=1\n", encoding="utf-8")

            # Without kwriteconfig6: atomic rewrite keeps other keys, deletes on None.
            with mock.patch.object(kconfig_io.shutil, "which", return_value=None):
                kconfig_io.write_kde_entries(path, [("Plugins", "liquidglassEnabled", "true"), ("Plugins", "old", None)])
            cp = kconfig_io.read_ini(path)
            self.assertEqual(cp.get("Plugins", "blurEnabled"), "false")
            self.assertEqual(cp.get("Plugins", "liquidglassEnabled"), "true")
            self.assertFalse(cp.has_option("Plugins", "old"))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["kwinrc"])  # no temp files left

            # With kwriteconfig6: nested groups map to repeated --group.
            with (
                mock.patch.object(kconfig_io.shutil, "which", return_value="/usr/bin/kwriteconfig6"),
                mock.patch.object(kconfig_io.subprocess, "run", return_value=mock.Mock(returncode=0)) as run,
            ):
                kconfig_io.write_kde_entries(path, [("Greeter][Wallpaper", "Image", "/a.jpg")])
            self.assertEqual(
                run.call_args.args[0],
                ["kwriteconfig6", "--file", str(path), "--group", "Greeter", "--group", "Wallpaper", "--key", "Image", "/a.jpg"],
            )

            # A deferred KWin reload only creates the flag file.
            flag = Path(tmp) / "reconfigure"
            with (
                mock.patch.dict(os.environ, {"LAYOFFOS_DEFER_KWIN_RECONFIGURE": str(flag)}),
                mock.patch.object(kconfig_io.subprocess, "run") as run,
            ):
                kconfig_io.kwin_reconfigure()
            self.assertTrue(flag.exists())
            run.assert_not_called()

    def test_apply_branding_keeps_only_one_dark_theme(self) -> None:
        mod = _load_script("apply_branding_mod", LIB_DIR / "apply-branding")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in (
                "usr/share/plasma/look-and-feel/org.kde.breeze.desktop",
                "usr/share/plasma/look-and-feel/org.kde.breezedark.desktop",
                "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.light",
                "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/layouts",
                "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/splash",
                "usr/share/plasma/desktoptheme/default",
                "usr/share/plasma/desktoptheme/breeze-light",
                "usr/share/plasma/desktoptheme/breeze-dark",
                "usr/share/plasma/desktoptheme/MacTahoeLiquidKde-Light",
                "usr/share/plasma/desktoptheme/MacTahoeLiquidKde-Dark",
                "usr/share/color-schemes",
                "usr/share/Kvantum/KvArc",
                "usr/share/Kvantum/KvantumAlt",
                "usr/share/Kvantum/mac-tahoe-liquid-kde",
                "usr/share/Kvantum/mac-tahoe-liquid-kdeDark",
                "usr/share/Kvantum/mac-tahoe-liquid-kdeFinderDark",
                "usr/share/themes/Breeze",
                "usr/share/themes/Breeze-Dark",
                "usr/share/themes/MacTahoeLiquidKde-Light",
                "usr/share/themes/MacTahoeLiquidKde-Dark",
                "usr/share/icons/MacTahoeLiquidKde",
                "usr/share/icons/MacTahoeLiquidKde-Dark",
                "usr/share/icons/MacTahoeLiquidKde-Icons",
                "usr/share/icons/MacTahoeLiquidKde-Icons-dark",
                "usr/share/icons/breeze",
                "usr/share/icons/breeze-dark",
            ):
                (root / rel).mkdir(parents=True, exist_ok=True)

            (root / "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/metadata.json").write_text(
                json.dumps({"KPlugin": {"Id": "org.kde.mac-tahoe-liquid-kde.dark"}}),
                encoding="utf-8",
            )
            (root / "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/defaults").write_text(
                "LookAndFeelPackage=org.kde.mac-tahoe-liquid-kde.dark\nColorScheme=MacTahoeLiquidKdeDark\n",
                encoding="utf-8",
            )
            (root / "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/splash/Splash.qml").write_text(
                "import QtQuick\nItem {}\n",
                encoding="utf-8",
            )
            for cs in ("BreezeClassic.colors", "BreezeLight.colors", "BreezeDark.colors", "KvArc.colors", "MacTahoeLiquidKdeLight.colors", "MacTahoeLiquidKdeDark.colors"):
                (root / "usr/share/color-schemes" / cs).write_text("[General]\nName=Test\n", encoding="utf-8")
            for ic in ("MacTahoeLiquidKde-Icons", "breeze", "breeze-dark"):
                (root / "usr/share/icons" / ic / "index.theme").write_text("[Icon Theme]\nName=Test\n", encoding="utf-8")

            orig_path = mod.Path
            mod.REMOVE_PATHS = [str(root) + p for p in mod.REMOVE_PATHS]
            mod.REMOVE_GLOBS = [(str(root) + d, pat) for d, pat in mod.REMOVE_GLOBS]

            def fake_path(p):
                s = str(p)
                if s.startswith("/") and not s.startswith(tmp):
                    return orig_path(str(root) + s)
                return orig_path(p)

            with mock.patch.object(mod, "Path", side_effect=fake_path):
                mod.remove_clutter()
                mod.replace_global_themes()
                mod.hide_extra_icon_themes()

            self.assertEqual(sorted(p.name for p in (root / "usr/share/plasma/desktoptheme").iterdir()), ["MacTahoeLiquidKde-Dark"])
            self.assertEqual(sorted(p.name for p in (root / "usr/share/color-schemes").iterdir()), ["MacTahoeLiquidKdeDark.colors"])
            self.assertEqual(sorted(p.name for p in (root / "usr/share/themes").iterdir()), ["MacTahoeLiquidKde-Dark"])
            self.assertIn("Hidden=true", (root / "usr/share/icons/breeze/index.theme").read_text(encoding="utf-8"))
            self.assertTrue(
                (root / "usr/share/plasma/look-and-feel/org.kde.breezedark.desktop/contents/splash/Splash.qml").is_file()
            )

    def test_sync_user_configs_migrates_updates_and_preserves_custom(self) -> None:
        sync_mod = _load_script("sync_user_configs_mod", LIB_DIR / "sync-user-configs")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skel = root / "skel"
            home = root / "home"
            cfg = home / ".config"
            state = home / ".local" / "state"
            (skel / ".config" / "plasma-workspace" / "env").mkdir(parents=True)
            cfg.mkdir(parents=True)

            (skel / ".config" / "kwinrc").write_text(
                "[Compositing]\nAllowTearing=false\nGLPreferBufferSwap=a\nLatencyPolicy=Medium\n"
                "[Effect-scale]\nDuration=180\nInScale=0.92\n",
                encoding="utf-8",
            )
            (skel / ".config" / "kdeglobals").write_text(
                "[KDE]\nAnimationDurationFactor=0.8\n",
                encoding="utf-8",
            )
            (skel / ".config" / "chrome-flags.conf").write_text("--enable-smooth-scrolling\n", encoding="utf-8")
            (skel / ".config" / "plasma-workspace" / "env" / "qt-style.sh").write_text(
                "export QT_STYLE_OVERRIDE=MacTahoe\n",
                encoding="utf-8",
            )

            # Simulate an already-installed user with older Layoff OS defaults + custom tweaks.
            (cfg / "kwinrc").write_text(
                "[Compositing]\nLatencyPolicy=Low\n[Windows]\nFocusPolicy=ClickToFocus\n",
                encoding="utf-8",
            )
            (cfg / "kdeglobals").write_text(
                "[KDE]\nAnimationDurationFactor=1.0\nSingleClick=false\n",
                encoding="utf-8",
            )

            changed = sync_mod.sync_user_configs(
                skel_root=skel, home_dir=home, cfg_dir=cfg, state_dir=state, reconfigure=False
            )
            self.assertIn(".config/kwinrc", changed)
            self.assertIn(".config/kdeglobals", changed)
            self.assertIn(".config/chrome-flags.conf", changed)
            self.assertTrue((cfg / "plasma-workspace" / "env" / "qt-style.sh").exists())

            kw = configparser.ConfigParser(interpolation=None)
            kw.optionxform = str
            kw.read(cfg / "kwinrc", encoding="utf-8")
            self.assertEqual(kw.get("Compositing", "GLPreferBufferSwap"), "a")
            self.assertEqual(kw.get("Compositing", "LatencyPolicy"), "Medium")
            self.assertEqual(kw.get("Effect-scale", "Duration"), "180")
            self.assertEqual(kw.get("Windows", "FocusPolicy"), "ClickToFocus")

            kg = configparser.ConfigParser(interpolation=None)
            kg.optionxform = str
            kg.read(cfg / "kdeglobals", encoding="utf-8")
            self.assertEqual(kg.get("KDE", "AnimationDurationFactor"), "0.8")
            self.assertEqual(kg.get("KDE", "SingleClick"), "false")

            # Running again immediately makes no changes.
            self.assertEqual(
                sync_mod.sync_user_configs(skel_root=skel, home_dir=home, cfg_dir=cfg, state_dir=state, reconfigure=False),
                [],
            )

            # Simulate user customizing Effect-scale.Duration, while leaving LatencyPolicy untouched.
            kw.set("Effect-scale", "Duration", "250")
            with (cfg / "kwinrc").open("w", encoding="utf-8") as fh:
                kw.write(fh, space_around_delimiters=False)

            # Simulate future layoffos-base upgrade updating skel defaults.
            (skel / ".config" / "kwinrc").write_text(
                "[Compositing]\nAllowTearing=false\nGLPreferBufferSwap=a\nLatencyPolicy=High\n"
                "[Effect-scale]\nDuration=140\nInScale=0.92\n",
                encoding="utf-8",
            )
            (skel / ".config" / "chrome-flags.conf").write_text("--enable-smooth-scrolling\n--ozone-platform-hint=auto\n", encoding="utf-8")

            changed2 = sync_mod.sync_user_configs(
                skel_root=skel, home_dir=home, cfg_dir=cfg, state_dir=state, reconfigure=False
            )
            self.assertIn(".config/kwinrc", changed2)
            self.assertIn(".config/chrome-flags.conf", changed2)

            kw2 = configparser.ConfigParser(interpolation=None)
            kw2.optionxform = str
            kw2.read(cfg / "kwinrc", encoding="utf-8")
            self.assertEqual(kw2.get("Compositing", "LatencyPolicy"), "High")
            self.assertEqual(kw2.get("Effect-scale", "Duration"), "250")  # user override preserved!
            self.assertIn("--ozone-platform-hint=auto", (cfg / "chrome-flags.conf").read_text(encoding="utf-8"))

    def test_sync_user_configs_manages_keys_present_in_skel(self) -> None:
        """Every managed kwinrc key must exist in the shipped skel kwinrc,
        otherwise it silently never reaches existing users."""
        sync_mod = _load_script("sync_user_configs_mod2", LIB_DIR / "sync-user-configs")
        skel = ROOT / "packages" / "layoffos-base" / "files" / "etc" / "skel" / ".config"
        for rel_name, keys in sync_mod.MANAGED_INI.items():
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            cp.optionxform = str
            cp.read(skel / rel_name, encoding="utf-8")
            for section, option in keys:
                self.assertTrue(cp.has_option(section, option), f"{rel_name} [{section}] {option} missing from skel")


class TestAppsAndPillStatus(unittest.TestCase):
    def test_pill_status_reads_local_state(self) -> None:
        pill = _load_script("pill_status_mod", LIB_DIR / "pill-status")
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp)
            (sdir / "mode").write_text("deepwork\n", encoding="utf-8")
            (sdir / "ghost-active").write_text("", encoding="utf-8")
            (sdir / "pending-updates.json").write_text(json.dumps({"count": 4}), encoding="utf-8")
            self.assertEqual(pill.read_pill_status(sdir), {"mode": "deepwork", "ghost": True, "updates": 4})

    def test_ask_eval_and_suggestions(self) -> None:
        ask = _load_script("layoffos_ask_mod", BIN_DIR / "layoffos-ask")
        self.assertEqual(ask._safe_eval("25*14"), 350)
        self.assertIsNone(ask._safe_eval("__import__('os').system('id')"))

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            (app_dir / "demo.desktop").write_text(
                "[Desktop Entry]\nType=Application\nName=Demo Editor\nGenericName=Text Editor\nExec=demo %F\n",
                encoding="utf-8",
            )
            apps = ask.discover_apps([app_dir])
            self.assertEqual(apps, [("Demo Editor", "Text Editor", "demo")])
            sug = ask.filter_suggestions("demo", apps, [])
            self.assertEqual(sug[0]["kind"], "app")
            self.assertEqual(sug[0]["payload"], "demo")

    def test_dropshelf_persistence_roundtrip(self) -> None:
        ds = _load_script("layoffos_dropshelf_mod", BIN_DIR / "layoffos-dropshelf")
        with tempfile.TemporaryDirectory() as tmp:
            sf = Path(tmp) / "dropshelf.json"
            items = [("url", "file:///tmp/demo.txt"), ("text", "hello world")]
            ds.save_shelf(items, sf)
            self.assertEqual(ds.load_shelf(sf), items)

    def test_dropshelf_kwin_rule_preserves_existing_rules(self) -> None:
        ds = _load_script("layoffos_dropshelf_mod", BIN_DIR / "layoffos-dropshelf")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            (cfg / "kwinrulesrc").write_text("[General]\ncount=1\nrules=custom-1\n\n[custom-1]\ntitle=Demo\n", encoding="utf-8")
            self.assertTrue(ds.ensure_kwin_rule(cfg, reconfigure=False))
            self.assertFalse(ds.ensure_kwin_rule(cfg, reconfigure=False))
            cp = configparser.ConfigParser(interpolation=None)
            cp.read(cfg / "kwinrulesrc", encoding="utf-8")
            self.assertEqual(cp.get("General", "count"), "2")
            self.assertEqual(cp.get("General", "rules"), "custom-1,layoffos-dropshelf")
            self.assertEqual(cp.get("layoffos-dropshelf", "title"), "DropShelf — Layoff OS")

    def test_dev_setup_command_validation(self) -> None:
        dev = _load_script("layoffos_dev_setup_mod", BIN_DIR / "layoffos-dev-setup")
        cmd = dev.build_install_command(["docker", "bogus;rm -rf /", "uv"], "tamiz")
        self.assertIn("pacman -Syu --needed --noconfirm docker uv", cmd)
        self.assertNotIn("bogus", cmd)
        self.assertIn("usermod -aG docker tamiz", cmd)


class TestPerformanceProfile(unittest.TestCase):
    def _ini(self, path: Path) -> configparser.ConfigParser:
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        cp.read(path, encoding="utf-8")
        return cp

    def test_lite_then_full_restores_previous_values(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            base, cfg = Path(tmp) / "state", Path(tmp) / "cfg"
            cfg.mkdir()
            (cfg / "kwinrc").write_text(
                "[Plugins]\nliquidglassEnabled=true\nkwin4_effect_shapecornersEnabled=false\n", encoding="utf-8")
            # AnimationDurationFactor unset before lite: must be removed again by full.
            (cfg / "kdeglobals").write_text("[General]\nColorScheme=Dark\n", encoding="utf-8")

            self.assertIsNone(pp.current_profile(base))
            self.assertTrue(pp.apply_lite(base=base, cfg=cfg))
            self.assertTrue(pp.is_lite(base))
            kwin = self._ini(cfg / "kwinrc")
            self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "false")
            self.assertEqual(kwin.get("Plugins", "magiclampEnabled"), "false")
            self.assertEqual(self._ini(cfg / "kdeglobals").get("KDE", "AnimationDurationFactor"), "0.5")
            # Applying lite again changes nothing.
            self.assertFalse(pp.apply_lite(base=base, cfg=cfg))

            # cfg is the user's config dir, as on a real system.
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg)}):
                self.assertTrue(pp.apply_full(base=base, cfg=cfg, skel=Path(tmp) / "no-skel"))
            self.assertEqual(pp.current_profile(base), "full")
            kwin = self._ini(cfg / "kwinrc")
            self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "true")
            self.assertEqual(kwin.get("Plugins", "kwin4_effect_shapecornersEnabled"), "false")
            self.assertFalse(kwin.has_option("Plugins", "magiclampEnabled"))
            kdeg = self._ini(cfg / "kdeglobals")
            self.assertFalse(kdeg.has_option("KDE", "AnimationDurationFactor"))
            self.assertEqual(kdeg.get("General", "ColorScheme"), "Dark")

    def test_delete_that_silently_fails_is_finished_by_fallback(self) -> None:
        import kconfig_io
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "kdeglobals"
            f.write_text("[General]\nA=1\n[KDE]\nAnimationDurationFactor=0.5\n", encoding="utf-8")
            with mock.patch.object(kconfig_io.shutil, "which", return_value="/usr/bin/kwriteconfig6"), \
                 mock.patch.object(kconfig_io, "_kwriteconfig", return_value=True):
                kconfig_io.write_kde_entries(f, [("KDE", "AnimationDurationFactor", None)])
            cp = self._ini(f)
            self.assertFalse(cp.has_option("KDE", "AnimationDurationFactor"))
            self.assertEqual(cp.get("General", "A"), "1")

    def test_full_without_saved_values_uses_skel(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            base, cfg, skel = Path(tmp) / "state", Path(tmp) / "cfg", Path(tmp) / "skel"
            cfg.mkdir()
            skel.mkdir()
            (skel / "kwinrc").write_text("[Plugins]\nliquidglassEnabled=true\n", encoding="utf-8")
            (cfg / "kwinrc").write_text("[Plugins]\nliquidglassEnabled=false\n", encoding="utf-8")
            # Already in Full: a user's own choices are not reset to skel.
            self.assertFalse(pp.apply_full(base=base, cfg=cfg, skel=skel))
            self.assertEqual(self._ini(cfg / "kwinrc").get("Plugins", "liquidglassEnabled"), "false")
            # In Lite with the saved values lost: skel defaults come back.
            pp.save_profile("lite", base)
            pp.apply_full(base=base, cfg=cfg, skel=skel)
            self.assertEqual(self._ini(cfg / "kwinrc").get("Plugins", "liquidglassEnabled"), "true")

    def test_config_files_system_then_user(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            system, cfg = Path(tmp) / "performance.conf", Path(tmp) / "cfg"
            system.write_text(
                "[Auto]\nEnabled=false\nMinRamGB=4  # inline comment\nMinCpuThreads=bogus\n"
                "[Lite]\nLiquidGlass=true\nAnimationDuration=3\n", encoding="utf-8")
            (cfg / "layoffos").mkdir(parents=True)
            (cfg / "layoffos" / "performance.conf").write_text(
                "[Auto]\nEnabled=true\n[Lite]\nRoundedCorners=yes\n", encoding="utf-8")
            conf = pp.load_config(system=system, cfg=cfg)
            self.assertFalse(conf.auto_enabled)       # [Auto] only from the system file
            self.assertEqual(conf.min_ram_gb, 4.0)
            self.assertEqual(conf.min_cpu_threads, 3)  # invalid value keeps the default
            self.assertTrue(conf.liquid_glass)
            self.assertTrue(conf.rounded_corners)      # user override
            self.assertEqual(conf.animation_duration, 1.0)  # clamped
            keys = pp.lite_keys(conf)
            self.assertNotIn(("kwinrc", "Plugins", "liquidglassEnabled"), keys)
            self.assertNotIn(("kdeglobals", "KDE", "AnimationDurationFactor"), keys)
            self.assertIn(("kwinrc", "Plugins", "magiclampEnabled"), keys)

            conf.magic_lamp = True
            pp.save_user_config(conf, cfg=cfg)
            self.assertTrue(pp.load_config(system=system, cfg=cfg).magic_lamp)
            pp.reset_user_config(cfg=cfg)
            self.assertFalse(pp.load_config(system=system, cfg=cfg).magic_lamp)

    def test_shipped_config_matches_defaults(self) -> None:
        import performance_profile as pp
        shipped = ROOT / "packages" / "layoffos-base" / "files" / "etc" / "layoffos" / "performance.conf"
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(pp.load_config(system=shipped, cfg=Path(tmp)), pp.PerfConfig())
            raw = configparser.ConfigParser(interpolation=None)
            raw.optionxform = str
            raw.read(shipped, encoding="utf-8")
            listed = {(sec, key) for sec in raw.sections() for key in raw.options(sec)}
            self.assertEqual(listed, {(sec, key) for sec, key, _ in pp._KEYS})

    def test_lite_reapplied_after_config_change(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            base, cfg = Path(tmp) / "state", Path(tmp) / "cfg"
            cfg.mkdir()
            (cfg / "kwinrc").write_text(
                "[Plugins]\nliquidglassEnabled=true\nkwin4_effect_shapecornersEnabled=true\n", encoding="utf-8")
            conf = pp.PerfConfig()
            pp.apply_lite(conf=conf, base=base, cfg=cfg)
            self.assertEqual(self._ini(cfg / "kwinrc").get("Plugins", "kwin4_effect_shapecornersEnabled"), "false")
            # User now keeps rounded corners in Lite: the saved value comes back.
            conf.rounded_corners = True
            pp.apply_lite(conf=conf, base=base, cfg=cfg)
            kwin = self._ini(cfg / "kwinrc")
            self.assertEqual(kwin.get("Plugins", "kwin4_effect_shapecornersEnabled"), "true")
            self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "false")
            pp.apply_full(base=base, cfg=cfg)
            self.assertEqual(self._ini(cfg / "kwinrc").get("Plugins", "liquidglassEnabled"), "true")

    def test_detect_low_end(self) -> None:
        import performance_profile as pp
        gib = 1024 * 1024
        hw_ok = "OpenGL renderer string: Mesa Intel(R) UHD Graphics 620 (KBL GT2)\n"
        sw = "OpenGL renderer string: llvmpipe (LLVM 19.1.0, 256 bits)\n"
        self.assertTrue(pp.detect_low_end(mem_kib=4 * gib - 300000, cpus=4, kwin_info=hw_ok)[0])
        self.assertTrue(pp.detect_low_end(mem_kib=8 * gib, cpus=2, kwin_info=hw_ok)[0])
        low, reason = pp.detect_low_end(mem_kib=8 * gib, cpus=8, kwin_info=sw)
        self.assertTrue(low)
        self.assertIn("graphics", reason)
        self.assertEqual(pp.detect_low_end(mem_kib=8 * gib - 400000, cpus=8, kwin_info=hw_ok), (False, ""))
        # KWin not answering yet: undecided, not "full".
        with mock.patch.object(pp, "_run", return_value=None):
            self.assertEqual(pp.detect_low_end(mem_kib=16 * gib, cpus=8), (None, ""))

    def test_sync_user_configs_leaves_lite_keys_alone(self) -> None:
        import performance_profile as pp
        sync_mod = _load_script("sync_user_configs_mod3", LIB_DIR / "sync-user-configs")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skel, home = root / "skel", root / "home"
            cfg, state = home / ".config", home / ".local" / "state"
            (skel / ".config").mkdir(parents=True)
            cfg.mkdir(parents=True)
            (skel / ".config" / "kwinrc").write_text(
                "[Compositing]\nLatencyPolicy=Low\n[Plugins]\nliquidglassEnabled=true\n", encoding="utf-8")
            (cfg / "kwinrc").write_text("[Plugins]\nliquidglassEnabled=true\n", encoding="utf-8")

            pp.apply_lite(base=state, cfg=cfg)
            sync_mod.sync_user_configs(skel_root=skel, home_dir=home, cfg_dir=cfg,
                                       state_dir=state, reconfigure=False)
            kwin = self._ini(cfg / "kwinrc")
            self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "false")
            self.assertEqual(kwin.get("Compositing", "LatencyPolicy"), "Low")

    def test_glass_settings_keep_shader_off_in_lite(self) -> None:
        import performance_profile as pp
        glass = _load_script("layoffos_glass_mod_lite", BIN_DIR / "layoffos-glass")
        with tempfile.TemporaryDirectory() as tmp:
            env = {"XDG_CONFIG_HOME": str(Path(tmp) / "cfg"), "XDG_STATE_HOME": str(Path(tmp) / "state")}
            with mock.patch.dict(os.environ, env):
                pp.save_profile("lite", None)
                glass.apply_glass_settings(opacity=40, reduce_transparency=False, reconfigure=False)
                kwin = self._ini(Path(env["XDG_CONFIG_HOME"]) / "kwinrc")
                self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "false")
                # Lite configured to keep the glass: the glass tool turns it on.
                pp.save_user_config(pp.PerfConfig(liquid_glass=True))
                glass.apply_glass_settings(opacity=40, reduce_transparency=False, reconfigure=False)
                kwin = self._ini(Path(env["XDG_CONFIG_HOME"]) / "kwinrc")
                self.assertEqual(kwin.get("Plugins", "liquidglassEnabled"), "true")


class TestBatteryLite(unittest.TestCase):
    def _supply(self, root: Path, name: str, **attrs: str) -> None:
        d = root / name
        d.mkdir(parents=True)
        for k, v in attrs.items():
            (d / k).write_text(v + "\n", encoding="utf-8")

    def test_power_state(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(pp.power_state(root), (None, None))  # desktop: no battery
            self._supply(root, "AC", type="Mains", online="0")
            self._supply(root, "BAT0", type="Battery", capacity="24", status="Discharging")
            self._supply(root, "hidpp_battery_0", type="Battery", scope="Device", capacity="5")
            self.assertEqual(pp.power_state(root), (True, 24))  # mouse battery ignored
            (root / "AC" / "online").write_text("1\n", encoding="utf-8")
            self.assertEqual(pp.power_state(root), (False, 24))

    def test_battery_lite_starts_and_ends(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            base, cfg = Path(tmp) / "state", Path(tmp) / "cfg"
            cfg.mkdir()
            (cfg / "kwinrc").write_text("[Plugins]\nliquidglassEnabled=true\n", encoding="utf-8")
            conf = pp.PerfConfig(battery_below_percent=30)
            pp.save_profile("full", base)

            self.assertIsNone(pp.update_battery_lite(True, 50, conf=conf, base=base, cfg=cfg))
            self.assertEqual(pp.update_battery_lite(True, 30, conf=conf, base=base, cfg=cfg), "lite")
            self.assertTrue(pp.is_lite(base))
            self.assertEqual(pp.current_profile(base), "full")  # the user's choice is unchanged
            self.assertEqual(self._get(cfg, "liquidglassEnabled"), "false")
            self.assertIsNone(pp.update_battery_lite(True, 25, conf=conf, base=base, cfg=cfg))

            self.assertEqual(pp.update_battery_lite(False, 26, conf=conf, base=base, cfg=cfg), "full")
            self.assertFalse(pp.is_lite(base))
            self.assertEqual(self._get(cfg, "liquidglassEnabled"), "true")

            # Full chosen during a battery Lite holds until plugged in.
            pp.update_battery_lite(True, 20, conf=conf, base=base, cfg=cfg)
            pp.dismiss_battery_lite(base)
            pp.apply_full(base=base, cfg=cfg)
            self.assertIsNone(pp.update_battery_lite(True, 15, conf=conf, base=base, cfg=cfg))
            self.assertFalse(pp.is_lite(base))
            pp.update_battery_lite(False, 15, conf=conf, base=base, cfg=cfg)
            self.assertEqual(pp.update_battery_lite(True, 15, conf=conf, base=base, cfg=cfg), "lite")

            # Battery saver off: the battery Lite ends.
            off = pp.PerfConfig(battery_enabled=False)
            self.assertEqual(pp.update_battery_lite(True, 15, conf=off, base=base, cfg=cfg), "full")

    def test_chosen_lite_survives_battery_end(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            base, cfg = Path(tmp) / "state", Path(tmp) / "cfg"
            cfg.mkdir()
            conf = pp.PerfConfig()
            pp.update_battery_lite(True, 10, conf=conf, base=base, cfg=cfg)
            pp.apply_lite(conf=conf, base=base, cfg=cfg)  # the user picks Lite meanwhile
            self.assertIsNone(pp.update_battery_lite(False, 10, conf=conf, base=base, cfg=cfg))
            self.assertTrue(pp.is_lite(base))
            self.assertFalse(pp.battery_lite_active(base))

    def _get(self, cfg: Path, key: str) -> str:
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        cp.read(cfg / "kwinrc", encoding="utf-8")
        return cp.get("Plugins", key)


class TestSystemConfig(unittest.TestCase):
    def test_defaults_generate_nothing(self) -> None:
        import system_config as sc
        shipped = ROOT / "packages" / "layoffos-base" / "files" / "etc" / "layoffos" / "layoffos.conf"
        self.assertEqual(sc.load(shipped), sc.SystemConfig())
        self.assertTrue(all(v is None for v in sc.drop_ins(sc.SystemConfig()).values()))

    def test_changed_values_become_drop_ins_and_are_removed_again(self) -> None:
        import system_config as sc
        with tempfile.TemporaryDirectory() as tmp:
            conf_file, etc = Path(tmp) / "layoffos.conf", Path(tmp) / "etc"
            conf_file.write_text(
                "[Memory]\nZramPercentOfRam=50\nZramAlgorithm=lz4\nOomPressureLimitPercent=999\n"
                "ZramMaxGB=abc\n[Journal]\nMaxSizeMB=100  # small disk\n[Updates]\nCheckEveryHours=0\n",
                encoding="utf-8")
            conf = sc.load(conf_file)
            self.assertEqual(conf.oomd_pressure_percent, 99)   # clamped
            self.assertEqual(conf.zram_max_gb, 8)              # invalid: default
            self.assertEqual(conf.update_check_hours, 0)
            changed = sc.write_drop_ins(conf, etc)
            self.assertEqual(len(changed), 3)
            zram = (etc / "systemd/zram-generator.conf.d/90-layoffos.conf").read_text(encoding="utf-8")
            self.assertIn("zram-size = min(ram * 50 / 100, 8192)", zram)
            self.assertIn("compression-algorithm = lz4", zram)
            self.assertIn("SystemMaxUse=100M",
                          (etc / "systemd/journald.conf.d/90-layoffos.conf").read_text(encoding="utf-8"))
            self.assertIn("ManagedOOMMemoryPressureLimit=99%",
                          (etc / "systemd/system/user@.service.d/90-layoffos-oomd.conf").read_text(encoding="utf-8"))
            self.assertEqual(sc.write_drop_ins(conf, etc), [])  # unchanged: nothing rewritten
            self.assertEqual(len(sc.write_drop_ins(sc.SystemConfig(), etc)), 3)
            self.assertFalse((etc / "systemd/journald.conf.d/90-layoffos.conf").exists())

    def test_update_check_interval(self) -> None:
        upd = _load_script("update_check_mod", LIB_DIR / "update-check")
        import system_config as sc
        with tempfile.TemporaryDirectory() as tmp:
            upd.LAST_CHECK = Path(tmp) / "last"
            with mock.patch.object(sc, "load", return_value=sc.SystemConfig(update_check_hours=6)):
                self.assertTrue(upd.due(now=100_000))          # never checked
                upd.LAST_CHECK.write_text("100000\n", encoding="utf-8")
                self.assertFalse(upd.due(now=100_000 + 3 * 3600))
                self.assertTrue(upd.due(now=100_000 + 6 * 3600))
            with mock.patch.object(sc, "load", return_value=sc.SystemConfig(update_check_hours=0)):
                self.assertFalse(upd.due(now=10**9))


class TestInstallerAndEffects(unittest.TestCase):
    def test_install_profile_minimal_removes_one_package_at_a_time(self) -> None:
        import subprocess
        script = LIB_DIR / "install-profile"
        with tempfile.TemporaryDirectory() as tmp:
            root, bindir, log = Path(tmp) / "root", Path(tmp) / "bin", Path(tmp) / "log"
            (root / "var/lib/pacman/local").mkdir(parents=True)
            bindir.mkdir()
            # Fake pacman: kate and discover are installed; removing discover fails.
            (bindir / "pacman").write_text(
                "#!/bin/sh\necho \"$*\" >> " + str(log) + "\n"
                "case \"$*\" in *-Qq\\ kate|*-Qq\\ discover) exit 0;; *-Qq*) exit 1;; *-Rns*discover) exit 1;; esac\n"
                "exit 0\n", encoding="utf-8")
            (bindir / "pacman").chmod(0o755)
            env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")
            res = subprocess.run(["bash", str(script), "minimal", str(root)], env=env,
                                 capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0)
            calls = log.read_text(encoding="utf-8").splitlines()
            removes = [c for c in calls if "-Rns" in c]
            self.assertEqual(removes, [f"--root {root} -Rns --noconfirm kate",
                                       f"--root {root} -Rns --noconfirm discover"])
            self.assertIn("kept discover", res.stdout)
            # Not an installed system: does nothing, still succeeds.
            res = subprocess.run(["bash", str(script), "minimal", str(Path(tmp) / "nope")], env=env,
                                 capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0)

    def test_kwin_plugin_keys_use_real_plugin_ids(self) -> None:
        """KWin ignores [Plugins] keys whose ID it does not know. IDs checked
        against KWin 6.8 (listOfEffects) on 08/12/2026."""
        known = {
            "blur", "click-wallpaper-reveal-desktop", "fadingpopups", "magiclamp", "scale",
            "liquidglass", "mttkde_controlcenter_transition", "mttkde_dock_flush", "overview",
            "kwin4_effect_shapecorners", "slide", "layoffos-fullscreen-focus",
            "layoffos-fullscreen-dock",
        }
        skel = ROOT / "packages" / "layoffos-base" / "files" / "etc" / "skel" / ".config" / "kwinrc"
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        cp.read(skel, encoding="utf-8")
        for key in cp.options("Plugins"):
            self.assertTrue(key.endswith("Enabled"), key)
            self.assertIn(key[: -len("Enabled")], known)
        import performance_profile as pp
        for _f, group, key in pp.CANDIDATE_KEYS:
            if group == "Plugins":
                self.assertIn(key[: -len("Enabled")], known)
        meta = json.loads((ROOT / "packages/layoffos-base/files/usr/share/kwin/scripts/"
                           "layoffos-fullscreen-focus/metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["KPlugin"]["Id"], "layoffos-fullscreen-focus")
        dock = ROOT / "packages/layoffos-base/files/usr/share/kwin/scripts/layoffos-fullscreen-dock"
        meta = json.loads((dock / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["KPlugin"]["Id"], "layoffos-fullscreen-dock")
        self.assertEqual(meta["X-Plasma-API"], "declarativescript")
        self.assertTrue((dock / "contents" / meta["X-Plasma-MainScript"]).is_file())



def _kwin_info(renderer: str, screens: list[tuple[int, int, int, float]], vendor: str = "Mesa") -> str:
    """KWin supportInformation text: screens as (width, height, refresh mHz, scale)."""
    out = ["Screens", "=======", f"Number of Screens: {len(screens)}", ""]
    for i, (w, h, hz, scale) in enumerate(screens):
        out += [f"Screen {i}:", "---------", f"Name: OUT-{i}", "Enabled: 1",
                f"Geometry: 0,0,{w}x{h}", f"Scale: {scale}", f"Refresh Rate: {hz}"]
    out += ["", "Compositing", "===========", f"OpenGL vendor string: {vendor}",
            f"OpenGL renderer string: {renderer}", ""]
    return "\n".join(out)


class TestGraphicsDetection(unittest.TestCase):
    GIB = 1024 * 1024

    def _detect(self, info: str, **conf):
        import performance_profile as pp
        return pp.detect_low_end(pp.PerfConfig(**conf), mem_kib=16 * self.GIB, cpus=8, kwin_info=info)

    def test_old_graphics_by_codename(self) -> None:
        low, reason = self._detect(_kwin_info("Mesa Intel(R) HD Graphics 4000 (IVB GT2)", [(1366, 768, 60000, 1)]))
        self.assertTrue(low)
        self.assertIn("HD Graphics 4000", reason)
        self.assertTrue(self._detect(_kwin_info("AMD CEDAR (DRM 2.50.0 / 6.12)", [(1920, 1080, 60000, 1)]))[0])
        self.assertTrue(self._detect(_kwin_info("NV137", [(1920, 1080, 60000, 1)], vendor="nouveau"))[0])
        # A modern iGPU at 1080p 60 Hz stays Full.
        self.assertEqual(self._detect(_kwin_info("Mesa Intel(R) Iris(R) Xe Graphics (TGL GT2)", [(1920, 1080, 60000, 1)])), (False, ""))
        # Codenames match whole words only: "SNB" must not match inside another word.
        self.assertFalse(self._detect(_kwin_info("Mesa Intel(R) Graphics (XSNBX)", [(1920, 1080, 60000, 1)]))[0])

    def test_codename_list_is_configurable(self) -> None:
        import performance_profile as pp
        with tempfile.TemporaryDirectory() as tmp:
            conf_file = Path(tmp) / "performance.conf"
            conf_file.write_text("[Auto]\nLowEndGraphics=TGL, ADL\nIntegratedMaxMegapixelsPerSecond=0\n", encoding="utf-8")
            conf = pp.load_config(system=conf_file, cfg=Path(tmp) / "cfg")
        self.assertEqual(conf.low_end_gpus, "TGL ADL")
        self.assertEqual(conf.integrated_max_mpx_per_sec, 0)
        info = _kwin_info("Mesa Intel(R) Iris(R) Xe Graphics (TGL GT2)", [(3840, 2160, 60000, 2)])
        self.assertTrue(pp.detect_low_end(conf, mem_kib=16 * self.GIB, cpus=8, kwin_info=info)[0])
        info = _kwin_info("Mesa Intel(R) HD Graphics 4000 (IVB GT2)", [(3840, 2160, 60000, 2)])
        self.assertEqual(pp.detect_low_end(conf, mem_kib=16 * self.GIB, cpus=8, kwin_info=info), (False, ""))

    def test_integrated_graphics_on_large_or_fast_screens(self) -> None:
        import performance_profile as pp
        xe = "Mesa Intel(R) Iris(R) Xe Graphics (TGL GT2)"
        # 4K at 60 Hz with 200% scaling: KWin reports 1920x1080 logical pixels.
        info = _kwin_info(xe, [(1920, 1080, 60000, 2)])
        self.assertAlmostEqual(pp.screen_pixel_rate(info) / 1e6, 497.664, places=2)
        low, reason = self._detect(info)
        self.assertTrue(low)
        self.assertIn("screen", reason)
        self.assertTrue(self._detect(_kwin_info("AMD Radeon Graphics (radeonsi, renoir, ACO)", [(2560, 1440, 143998, 1)]))[0])
        # 1440p at 60 Hz, and two 1080p screens at 75 Hz, stay Full.
        self.assertFalse(self._detect(_kwin_info(xe, [(2560, 1440, 60000, 1)]))[0])
        self.assertFalse(self._detect(_kwin_info(xe, [(1920, 1080, 74973, 1)] * 2))[0])
        # Discrete cards are not limited by screen size.
        self.assertFalse(self._detect(_kwin_info("Mesa Intel(R) Arc(tm) A770 Graphics (DG2)", [(3840, 2160, 144000, 1)]))[0])
        self.assertFalse(self._detect(_kwin_info("AMD Radeon RX 7800 XT (radeonsi, navi32, ACO)", [(3840, 2160, 144000, 1)]))[0])
        # 0 turns the screen check off.
        self.assertFalse(self._detect(info, integrated_max_mpx_per_sec=0)[0])

    def test_software_rendering_switch_still_respected(self) -> None:
        info = _kwin_info("llvmpipe (LLVM 19.1.0, 256 bits)", [(1920, 1080, 60000, 1)])
        self.assertTrue(self._detect(info)[0])
        self.assertFalse(self._detect(info, detect_software_rendering=False)[0])

    def test_shipped_config_matches_defaults(self) -> None:
        import performance_profile as pp
        shipped = pp.load_config(system=ROOT / "packages/layoffos-base/files/etc/layoffos/performance.conf",
                                 cfg=Path("/nonexistent-layoffos"))
        self.assertEqual(shipped.low_end_gpus, pp.DEFAULT_LOW_END_GPUS)
        self.assertEqual(shipped.integrated_gpus, pp.DEFAULT_INTEGRATED_GPUS)
        self.assertEqual(shipped.integrated_max_mpx_per_sec, pp.PerfConfig().integrated_max_mpx_per_sec)


class TestHardwareDrivers(unittest.TestCase):
    PCI_IDS = (
        "# test pci.ids\n"
        "10de  NVIDIA Corporation\n"
        "\t1c03  GP106 [GeForce GTX 1060 6GB]\n"
        "\t1f08  TU106 [GeForce RTX 2060 Rev. A]\n"
        "\t0fc6  GK107 [GeForce GTX 650]\n"
        "\t\t1043 8428  subsystem line\n"
        "14e4  Broadcom Inc. and subsidiaries\n"
        "\t43b1  BCM4352 802.11ac Dual Band Wireless Network Adapter\n"
        "8086  Intel Corporation\n"
    )

    def _sysfs(self, root: Path, devices: list[tuple[str, str, str, str, str | None]]) -> Path:
        sysfs = root / "devices"
        drivers = root / "drivers"
        for slot, vendor, device, cls, driver in devices:
            d = sysfs / slot
            d.mkdir(parents=True)
            (d / "vendor").write_text(f"0x{vendor}\n")
            (d / "device").write_text(f"0x{device}\n")
            (d / "class").write_text(f"0x{cls}\n")
            if driver:
                (drivers / driver).mkdir(parents=True, exist_ok=True)
                (d / "driver").symlink_to(drivers / driver)
        return sysfs

    def _plan(self, devices, virt="none"):
        import hardware_drivers as hd
        with tempfile.TemporaryDirectory() as tmp:
            ids = Path(tmp) / "pci.ids"
            ids.write_text(self.PCI_IDS, encoding="utf-8")
            sysfs = self._sysfs(Path(tmp), devices)
            found = hd.pci_devices(sysfs)
            return hd.plan_for(found, virt, ids)

    def test_intel_amd_laptop_needs_nothing(self) -> None:
        plan = self._plan([("0000:00:02.0", "8086", "9a49", "030000", "i915"),
                           ("0000:00:14.3", "8086", "a0f0", "028000", "iwlwifi")])
        self.assertEqual((plan.packages, plan.notes), ([], []))

    def test_nvidia_turing_gets_nvidia_open(self) -> None:
        plan = self._plan([("0000:01:00.0", "10de", "1f08", "030000", "nouveau")])
        self.assertEqual(plan.packages, ["nvidia-open"])
        self.assertTrue(plan.nvidia)

    def test_older_nvidia_keeps_nouveau_and_names_the_aur_driver(self) -> None:
        plan = self._plan([("0000:01:00.0", "10de", "1c03", "030000", "nouveau")])
        self.assertEqual(plan.packages, [])
        self.assertIn("nvidia-580xx-dkms", plan.notes[0])
        plan = self._plan([("0000:01:00.0", "10de", "0fc6", "030000", "nouveau")])
        self.assertIn("nvidia-470xx-dkms", plan.notes[0])
        # Not in pci.ids: nouveau, no guess.
        plan = self._plan([("0000:01:00.0", "10de", "ffff", "030000", "nouveau")])
        self.assertEqual(plan.packages, [])
        self.assertNotIn("dkms", plan.notes[0])

    def test_broadcom_wifi_only_without_a_kernel_driver(self) -> None:
        plan = self._plan([("0000:02:00.0", "14e4", "43b1", "028000", None)])
        self.assertEqual(plan.packages, ["broadcom-wl-dkms", "linux-headers"])
        plan = self._plan([("0000:02:00.0", "14e4", "43b1", "028000", "brcmfmac")])
        self.assertEqual(plan.packages, [])

    def test_virtual_machines_get_guest_tools(self) -> None:
        plan = self._plan([], "oracle")
        self.assertEqual((plan.packages, plan.services), (["virtualbox-guest-utils"], ["vboxservice.service"]))
        self.assertEqual(self._plan([], "kvm").packages, ["spice-vdagent", "qemu-guest-agent"])
        self.assertEqual(self._plan([], "vmware").services, ["vmtoolsd.service", "vmware-vmblock-fuse.service"])
        self.assertEqual(self._plan([], "microsoft").packages, [])

    def test_drop_kms_hook(self) -> None:
        import hardware_drivers as hd
        with tempfile.TemporaryDirectory() as tmp:
            conf = Path(tmp) / "mkinitcpio.conf"
            conf.write_text("# kms comment stays\nMODULES=()\n"
                            "HOOKS=(base systemd plymouth autodetect microcode modconf kms keyboard sd-vconsole block filesystems fsck)\n")
            self.assertTrue(hd.drop_kms_hook(conf))
            text = conf.read_text()
            self.assertIn("HOOKS=(base systemd plymouth autodetect microcode modconf keyboard sd-vconsole block filesystems fsck)", text)
            self.assertIn("# kms comment stays", text)
            self.assertFalse(hd.drop_kms_hook(conf))

    def test_installer_runs_drivers_before_initramfs(self) -> None:
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        cal = ROOT / "profile/airootfs/etc/calamares"
        settings = yaml.safe_load((cal / "settings.conf").read_text())
        execs = [m for step in settings["sequence"] if "exec" in step for m in step["exec"]]
        self.assertLess(execs.index("shellprocess@drivers"), execs.index("shellprocess@prepare-boot"))
        conf = yaml.safe_load((cal / "modules/shellprocess-drivers.conf").read_text())
        self.assertTrue(conf["dontChroot"])
        self.assertIn("--installer", conf["script"][0]["command"])



GLASS_DIR = ROOT / "packages/layoffos-base/files/usr/lib/qt6/qml/org/layoffos/glass"


def _jokes_engine():
    """A QJSEngine with Jokes.js loaded, or None without PyQt6."""
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtQml import QJSEngine
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        return None
    _jokes_engine.app = QApplication.instance() or QApplication([])  # keep a reference
    engine = QJSEngine()
    src = (GLASS_DIR / "Jokes.js").read_text(encoding="utf-8").replace(".pragma library", "", 1)
    result = engine.evaluate(src, "Jokes.js")
    assert not result.isError(), result.toString()
    return engine


class TestPersonality(unittest.TestCase):
    def setUp(self) -> None:
        self.js = _jokes_engine()
        if self.js is None:
            self.skipTest("PyQt6 is not installed")

    def _eval(self, expr: str):
        value = self.js.evaluate(expr)
        self.assertFalse(value.isError(), value.toString())
        return value.toVariant()

    def test_off_and_light_keep_plasma_wording(self) -> None:
        self.assertEqual(self._eval('quips("off", new Date(), 10)'), [])
        self.assertEqual(self._eval('failMessage("off", 1, "Unlocking failed")'), "Unlocking failed")
        self.assertEqual(self._eval('failMessage("light", 3, "Unlocking failed")'), "Unlocking failed")
        self.assertEqual(self._eval('capsLock("light", "Caps Lock is on")'), "Caps Lock is on")
        self.assertEqual(self._eval('badge("off", "lock", 1)'), "")
        self.assertEqual(self._eval('greeting("off", "Alex Example", 5, new Date())'), "")
        self.assertEqual(self._eval('logoutLine("off", 3)'), "")
        self.assertEqual(self._eval('timeQuips("light", new Date(2026, 11, 4, 9, 30))'), [])

    def test_full_jokes(self) -> None:
        self.assertNotEqual(self._eval('failMessage("full", 1, "Unlocking failed")'), "Unlocking failed")
        # Many failures in a row: the lines calm down.
        self.assertIn("Take your time", self._eval('failMessage("full", 7, "x") + failMessage("full", 8, "x")'))
        # Friday 4 December 2026, 9:30: the 9 AM and Friday lines.
        friday = self._eval('timeQuips("full", new Date(2026, 11, 4, 9, 30))')
        self.assertTrue(any("9 AM" in q for q in friday))
        self.assertTrue(any("Friday" in q for q in friday))
        self.assertIn("Days without a meeting: 12.", self._eval('quips("full", new Date(2026, 11, 2, 15, 0), 12)'))
        # Greeting uses the first name only.
        hello = self._eval('greeting("full", "Alex Example", 49, new Date(2026, 11, 8, 10, 0))')
        self.assertIn("Alex", hello)
        self.assertNotIn("Example", hello)
        self.assertTrue(self._eval('badge("full", "login", 2)').startswith("STATUS:"))
        for level in ("full", "light", "off"):
            self.assertEqual(len(self._eval(f'splashLines("{level}")')), 6)

    def test_humour_setting_and_markers(self) -> None:
        import system_config as sc
        with tempfile.TemporaryDirectory() as tmp:
            conf_file = Path(tmp) / "layoffos.conf"
            state = Path(tmp) / "state"
            conf_file.write_text("[Personality]\nHumour=Light\n", encoding="utf-8")
            conf = sc.load(conf_file)
            self.assertEqual(conf.humour, "light")
            self.assertTrue(sc.write_humour_marker(conf, state))
            self.assertEqual([p.name for p in state.iterdir()], ["humour-light"])
            self.assertFalse(sc.write_humour_marker(conf, state))
            conf_file.write_text("[Personality]\nHumour=off\n", encoding="utf-8")
            self.assertTrue(sc.write_humour_marker(sc.load(conf_file), state))
            self.assertEqual([p.name for p in state.iterdir()], ["humour-off"])
            conf_file.write_text("[Personality]\nHumour=hilarious\n", encoding="utf-8")
            conf = sc.load(conf_file)
            self.assertEqual(conf.humour, "full")
            self.assertTrue(sc.write_humour_marker(conf, state))
            self.assertEqual(list(state.iterdir()), [])
        shipped = sc.load(ROOT / "packages/layoffos-base/files/etc/layoffos/layoffos.conf")
        self.assertEqual(shipped.humour, sc.SystemConfig().humour)
        # Humour makes no systemd drop-in.
        self.assertTrue(all(v is None for v in sc.drop_ins(shipped).values()))

    def test_plymouth_humour_line_matches_apply_splash(self) -> None:
        import re
        script = (ROOT / "packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script").read_text()
        self.assertEqual(len(re.findall(r'^HUMOUR = "full";$', script, flags=re.M)), 1)
        apply = (LIB_DIR / "apply-splash").read_text()
        self.assertIn('s/^HUMOUR = \\"[a-z]+\\";/', apply)


class TestPlasmaScreenPatches(unittest.TestCase):
    STOCK_LOCK = (
        "/* licence */\nimport QtQuick\nimport org.kde.kirigami as Kirigami\n\nItem {\n"
        "    function fail() {\n"
        '            const msg = i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:status", "Unlocking failed");\n'
        "    }\n"
        "        WallpaperFader {\n        }\n\n"
        "        DropShadow {\n            id: clockShadow\n        }\n"
        '                        parts.push(i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:status", "Caps Lock is on"));\n'
        "}\n"
    )

    def _mod(self):
        return _load_script("apply_branding_patch_mod", LIB_DIR / "apply-branding")

    def test_lock_screen_patch(self) -> None:
        mod = self._mod()
        out = mod.patch_lock_screen_text(self.STOCK_LOCK)
        self.assertIsNotNone(out)
        self.assertIn("import org.layoffos.glass", out)
        self.assertIn("LayoffGlassDecor {", out)
        self.assertLess(out.index("LayoffGlassDecor {"), out.index("DropShadow {"))
        self.assertIn('layoffDecor.failMessage(i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:status", "Unlocking failed"));', out)
        self.assertIn('parts.push(layoffDecor.capsLockMessage(i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:status", "Caps Lock is on")));', out)
        # Idempotent, and a changed upstream file is left alone.
        self.assertEqual(mod.patch_lock_screen_text(out), out)
        self.assertIsNone(mod.patch_lock_screen_text(self.STOCK_LOCK.replace("Unlocking failed", "Login failed")))

    def test_logout_patch(self) -> None:
        mod = self._mod()
        out = mod.patch_logout_text("import QtQuick\n\nItem {\n    id: root\n}\n")
        self.assertTrue(out.rstrip().endswith("LayoffLogoutLine {}\n}"))
        self.assertIn("import org.layoffos.glass", out)
        self.assertEqual(mod.patch_logout_text(out), out)

    def test_real_plasma_files_patch_when_installed(self) -> None:
        mod = self._mod()
        shell = Path("/usr/share/plasma/shells/org.kde.plasma.desktop/contents")
        lock = shell / "lockscreen/LockScreenUi.qml"
        if not lock.is_file():
            self.skipTest("Plasma is not installed")
        self.assertIsNotNone(mod.patch_lock_screen_text(lock.read_text(encoding="utf-8")))
        self.assertIsNotNone(mod.patch_logout_text((shell / "logout/Logout.qml").read_text(encoding="utf-8")))

    def test_patch_plasma_screens_writes_files(self) -> None:
        mod = self._mod()
        with tempfile.TemporaryDirectory() as tmp:
            shell = Path(tmp)
            (shell / "lockscreen").mkdir()
            (shell / "logout").mkdir()
            (shell / "lockscreen/LockScreenUi.qml").write_text(self.STOCK_LOCK, encoding="utf-8")
            (shell / "logout/Logout.qml").write_text("import QtQuick\nItem {\n}\n", encoding="utf-8")
            mod.patch_plasma_screens(shell)
            self.assertIn(mod.PATCH_MARK, (shell / "lockscreen/LockScreenUi.qml").read_text())
            self.assertIn("LayoffLogoutLine", (shell / "logout/Logout.qml").read_text())

    def test_qml_module_lists_its_types(self) -> None:
        qmldir = (GLASS_DIR / "qmldir").read_text()
        for qml in GLASS_DIR.glob("*.qml"):
            self.assertIn(f"{qml.stem} 1.0 {qml.name}", qmldir)
        splash = ROOT / "packages/layoffos-base/files/usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/splash/Splash.qml"
        self.assertIn("LayoffSplash", splash.read_text())
        skel = configparser.ConfigParser()
        skel.read(ROOT / "packages/layoffos-base/files/etc/skel/.config/ksplashrc")
        self.assertEqual(skel.get("KSplash", "Theme"), "org.kde.breezedark.desktop")

    def test_sddm_uses_decor_functions_that_exist(self) -> None:
        import re
        main = (ROOT / "packages/layoffos-base/files/usr/share/sddm/themes/layoffos-sddm/Main.qml").read_text()
        decor = (GLASS_DIR / "LayoffGlassDecor.qml").read_text()
        for fn in set(re.findall(r"glassDecor\.(\w+)\(", main)):
            self.assertIn(f"function {fn}(", decor)


class TestPackaging(unittest.TestCase):
    def test_efi_bootloader_name_is_one_calamares_knows(self) -> None:
        # Calamares 3.4 compares efiBootLoader exactly; on UEFI an unknown
        # value (such as "GRUB") skips the bootloader with no error.
        import re
        conf = (ROOT / "profile/airootfs/etc/calamares/modules/bootloader.conf").read_text()
        value = re.search(r'^efiBootLoader:\s*"([^"]*)"', conf, re.M).group(1)
        self.assertIn(value, {"grub", "systemd-boot", "sb-shim", "refind", "clr-boot-manager"})

    def _calamares(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        cal = ROOT / "profile/airootfs/etc/calamares"
        settings = yaml.safe_load((cal / "settings.conf").read_text())
        execs = [m for step in settings["sequence"] if "exec" in step for m in step["exec"]]
        return execs, lambda name: yaml.safe_load((cal / "modules" / f"{name}.conf").read_text())

    def _image_packages(self) -> set[str]:
        return {
            line.strip() for line in (ROOT / "profile/packages.x86_64").read_text().splitlines()
            if line.strip() and not line.startswith("#")
        }

    def test_encrypted_installs_can_unlock_the_disk(self) -> None:
        # Calamares offers encryption by default. Without initcpiocfg the
        # initramfs has no sd-encrypt hook and the new system cannot boot.
        execs, conf = self._calamares()
        order = ["unpackfs", "luksbootkeyfile", "fstab", "keyboard", "initcpiocfg",
                 "shellprocess@drivers", "shellprocess@prepare-boot", "grubcfg", "bootloader"]
        self.assertEqual(sorted(order, key=execs.index), order)
        self.assertTrue(conf("initcpiocfg")["useSystemdHook"])
        self.assertEqual(conf("partition")["luksGeneration"], "luks1")
        # Hooks Calamares may add that the image cannot build.
        self.assertLessEqual({"openswap", "lvm2"}, set(conf("initcpiocfg")["hooks"]["remove"]))

    def test_fsck_hook_is_restored_before_the_initramfs(self) -> None:
        import subprocess
        _, conf = self._calamares()
        script = conf("shellprocess-prepare-boot")["script"]
        fix = next(c for c in script if "fsck" in c)
        self.assertLess(script.index(fix), script.index("mkinitcpio -P"))
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "mkinitcpio.conf"
            for before in ("HOOKS=(base systemd filesystems)", "HOOKS=(base systemd filesystems fsck)"):
                f.write_text(before + "\n")
                subprocess.run(["sh", "-c", fix.replace("/etc/mkinitcpio.conf", str(f))], check=True)
                self.assertEqual(f.read_text(), "HOOKS=(base systemd filesystems fsck)\n")

    def test_calamares_patches_are_present_and_match(self) -> None:
        # aur/calamares/.gitignore hides everything not listed in it, so a new
        # patch is easily left out of a commit and breaks the package build.
        import hashlib
        import re
        folder = ROOT / "aur/calamares"
        pkgbuild = (folder / "PKGBUILD").read_text()
        patches = re.findall(r'"([\w.-]+\.patch)"', pkgbuild.split("sha256sums")[0])
        self.assertIn("kpmcore-26.12.patch", patches)
        for name in patches:
            self.assertIn(hashlib.sha256((folder / name).read_bytes()).hexdigest(), pkgbuild)
            self.assertIn(f"!{name}\n", (folder / ".gitignore").read_text())

    def test_every_offered_filesystem_has_its_tools(self) -> None:
        _, conf = self._calamares()
        tools = {"ext4": "e2fsprogs", "btrfs": "btrfs-progs", "xfs": "xfsprogs", "f2fs": "f2fs-tools"}
        for fs in conf("partition")["availableFileSystemTypes"]:
            self.assertIn(tools[fs], self._image_packages())

    def test_firewall_page_has_a_running_backend(self) -> None:
        _, conf = self._calamares()
        self.assertLessEqual({"plasma-firewall", "firewalld"}, self._image_packages())
        self.assertIn({"name": "firewalld.service", "action": "enable", "mandatory": False},
                      conf("services-systemd")["units"])

    def test_grub_looks_for_other_systems(self) -> None:
        # Calamares reads GRUB settings only from `defaults`, and only uses
        # them on an existing /etc/default/grub with always_use_defaults.
        _, conf = self._calamares()
        self.assertTrue(conf("grubcfg")["always_use_defaults"])
        self.assertIs(conf("grubcfg")["defaults"]["GRUB_DISABLE_OS_PROBER"], False)

    def test_installer_commands_use_only_calamares_variables(self) -> None:
        # Calamares reads every $name or ${name} in a command as its own
        # variable and fails the install when it does not know one.
        import re
        known = {"ROOT", "USER"}
        for conf in (ROOT / "profile/airootfs/etc/calamares/modules").glob("*.conf"):
            for line in conf.read_text().splitlines():
                if line.lstrip().startswith("#"):
                    continue
                for name in re.findall(r"\$\{?([^}\s/\"\\]*)", line):
                    self.assertIn(name, known, f"{conf.name}: {line.strip()}")

    def test_kernel_images_are_copied_to_boot(self) -> None:
        import subprocess
        import tempfile
        script = LIB_DIR / "install-kernel-images"
        with tempfile.TemporaryDirectory() as root:
            for pkgbase in ("linux", "linux-lts"):
                mod = Path(root, "usr/lib/modules", f"6.0-{pkgbase}")
                mod.mkdir(parents=True)
                (mod / "vmlinuz").write_text(pkgbase)
                (mod / "pkgbase").write_text(pkgbase + "\n")
            subprocess.run(["bash", str(script), root], check=True, capture_output=True)
            for pkgbase in ("linux", "linux-lts"):
                self.assertEqual(Path(root, f"boot/vmlinuz-{pkgbase}").read_text(), pkgbase)
        with tempfile.TemporaryDirectory() as root:
            # GRUB cannot read a kernel that ends in a hole on btrfs.
            mod = Path(root, "usr/lib/modules/6.0")
            mod.mkdir(parents=True)
            (mod / "pkgbase").write_text("linux\n")
            with open(mod / "vmlinuz", "wb") as f:
                f.write(b"k" * 65536)
                f.truncate(131072)
            subprocess.run(["bash", str(script), root], check=True, capture_output=True)
            with open(Path(root, "boot/vmlinuz-linux"), "rb") as f:
                self.assertEqual(os.lseek(f.fileno(), 0, os.SEEK_HOLE), 131072)
        with tempfile.TemporaryDirectory() as root:
            empty = subprocess.run(["bash", str(script), root], capture_output=True)
            self.assertNotEqual(empty.returncode, 0)

    def test_installer_tools_are_in_the_image(self) -> None:
        # Calamares modules call these programs; a missing one fails the
        # install with exit code 127 (command not found).
        listed = {
            line.strip() for line in (ROOT / "profile/packages.x86_64").read_text().splitlines()
            if line.strip() and not line.startswith("#")
        }
        settings = (ROOT / "profile/airootfs/etc/calamares/settings.conf").read_text()
        needed = {"unpackfs": "rsync", "bootloader": "grub", "partition": "parted"}
        for module, package in needed.items():
            if f"- {module}" in settings:
                self.assertIn(package, listed, f"{module} needs {package}")

    def test_every_script_in_lib_is_made_executable(self) -> None:
        pkgbuild = (ROOT / "packages/layoffos-base/PKGBUILD").read_text()
        for f in LIB_DIR.iterdir():
            if f.is_file() and f.read_bytes()[:2] == b"#!":
                self.assertIn(f'"$pkgdir"/usr/lib/layoffos/{f.name}', pkgbuild, f.name)

    def test_quote_prints_a_line_and_respects_humour(self) -> None:
        import subprocess
        files = ROOT / "packages/layoffos-base/files"
        quotes = files / "usr/share/layoffos/quotes.txt"
        script = (files / "usr/bin/layoffos-quote").read_text().replace("/usr/share/layoffos/quotes.txt", str(quotes))
        out = subprocess.run(["bash", "-c", script, "layoffos-quote", "--force"], capture_output=True, text=True, check=True).stdout.strip()
        lines = [l for l in quotes.read_text().splitlines() if l.strip() and not l.startswith("#")]
        self.assertIn(out, lines)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "humour-off").touch()
            quiet = script.replace("/var/lib/layoffos/", tmp + "/")
            out = subprocess.run(["bash", "-c", quiet, "layoffos-quote"], capture_output=True, text=True, check=True).stdout
            self.assertEqual(out, "")


class TestAuditFixesAndNewFeatures(unittest.TestCase):
    def test_duplicate_dropins_removed_and_tuning_fixed(self) -> None:
        base = ROOT / "packages/layoffos-base/files/usr/lib"
        self.assertFalse((base / "systemd/journald.conf.d/99-layoffos.conf").exists())
        self.assertFalse((base / "udev/rules.d/60-ioschedulers.rules").exists())
        io_rules = (base / "udev/rules.d/60-layoffos-ioschedulers.rules").read_text(encoding="utf-8")
        self.assertIn('SUBSYSTEM=="block"', io_rules)
        self.assertIn('ENV{DEVTYPE}=="disk"', io_rules)
        perf = (base / "sysctl.d/99-layoffos-perf.conf").read_text(encoding="utf-8")
        self.assertIn("-kernel.nmi_watchdog = 0", perf)
        bbr = (base / "modules-load.d/layoffos-bbr.conf").read_text(encoding="utf-8")
        self.assertIn("tcp_bbr", bbr)
        self.assertIn("sch_fq", bbr)
        theme_svc = (base / "systemd/user/layoffos-theme-sync.service").read_text(encoding="utf-8")
        self.assertIn("ConditionEnvironment=|WAYLAND_DISPLAY", theme_svc)
        self.assertIn("ConditionEnvironment=|DISPLAY", theme_svc)

    def test_ask_eval_dos_guard_and_new_commands(self) -> None:
        ask = _load_script("layoffos_ask_mod_ext", BIN_DIR / "layoffos-ask")
        self.assertIsNone(ask._safe_eval("9**9**9"))
        self.assertEqual(ask._safe_eval("2**10"), 1024)
        self.assertIsNone(ask._safe_eval("True + 1"))
        for query in ("wifi on", "wifi off", "bluetooth on", "bluetooth off", "lounge", "hub", "excuse", "lite mode"):
            sug = ask.filter_suggestions(query, [], [])
            self.assertTrue(sug, f"No suggestion returned for {query!r}")
            self.assertEqual(sug[0]["kind"], "query")

    def test_duplicate_ini_resilience_and_corner_clamping(self) -> None:
        glass_ui = _load_script("glass_ui_dup_mod", LIB_DIR / "glass_ui.py")
        glass = _load_script("layoffos_glass_dup_mod", BIN_DIR / "layoffos-glass")
        ds = _load_script("layoffos_dropshelf_dup_mod", BIN_DIR / "layoffos-dropshelf")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            (cfg / "kdeglobals").write_text(
                "[MacTahoeLiquidKde]\nGlassOpacity=50\nGlassOpacity=70\n",
                encoding="utf-8",
            )
            (cfg / "kwinrc").write_text(
                "[Round-Corners]\nSize=12\nSize=99\n",
                encoding="utf-8",
            )
            (cfg / "kwinrulesrc").write_text(
                "[General]\ncount=1\ncount=1\nrules=custom-1\n\n[custom-1]\ntitle=Demo\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
                state = glass_ui.read_theme_state()
                self.assertEqual(state["opacity"], 70)
                self.assertEqual(state["corner_radius"], 32)
                res = glass.apply_glass_settings(corner_radius=99, reconfigure=False)
                self.assertEqual(res["corner_radius"], 32)
                res_low = glass.apply_glass_settings(corner_radius=1, reconfigure=False)
                self.assertEqual(res_low["corner_radius"], 8)
            self.assertTrue(ds.ensure_kwin_rule(cfg, reconfigure=False))

    def test_system_config_set_humour_roundtrip(self) -> None:
        import system_config as sc
        with tempfile.TemporaryDirectory() as tmp:
            conf = Path(tmp) / "layoffos.conf"
            conf.write_text(
                "# Top comment\n[Journal]\nMaxSizeMB=256\n\n[Personality]\n# Tone\nHumour=full\n",
                encoding="utf-8",
            )
            for level in ("light", "off", "full"):
                self.assertEqual(sc.set_humour(level, conf), level)
                self.assertEqual(sc.load(conf).humour, level)
                raw = conf.read_text(encoding="utf-8")
                self.assertIn("# Top comment", raw)
                self.assertIn("MaxSizeMB=256", raw)
                self.assertIn("# Tone", raw)
            with self.assertRaises(ValueError):
                sc.set_humour("sarcastic", conf)

    def test_layoffos_hub_helpers_and_shortcut(self) -> None:
        hub = _load_script("layoffos_hub_mod", BIN_DIR / "layoffos-hub")
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "installed"
            self.assertEqual(hub.days_since_install(marker, now=1000.0), -1)
            marker.touch()
            os.utime(marker, (1_000_000.0, 1_000_000.0))
            self.assertEqual(hub.days_since_install(marker, now=1_000_000.0 + 5 * 86400 + 10), 5)
        self.assertEqual(hub.freedom_rank(0), "Freshly Escaped")
        self.assertEqual(hub.freedom_rank(3), "Junior Unbothered")
        self.assertEqual(hub.freedom_rank(14), "Senior Lounge Architect")
        self.assertEqual(hub.freedom_rank(60), "Staff Nap Engineer")
        self.assertEqual(hub.freedom_rank(120), "VP of Zero Meetings")
        self.assertEqual(hub.freedom_rank(400), "Emeritus Couch Legend")
        self.assertEqual(hub.generate_excuse(0), hub.EXCUSES[0])
        self.assertEqual(hub.generate_ooo(1), hub.OOO_REPLIES[1])
        self.assertTrue(len(hub.SHORTCUTS) >= 10)
        desktop = ROOT / "packages/layoffos-base/files/usr/share/applications/layoffos-hub.desktop"
        self.assertTrue(desktop.is_file())
        self.assertIn("Exec=/usr/bin/layoffos-hub", desktop.read_text(encoding="utf-8"))
        shortcuts = (ROOT / "packages/layoffos-base/files/etc/skel/.config/kglobalshortcutsrc").read_text(encoding="utf-8")
        self.assertIn("[services][layoffos-hub.desktop]", shortcuts)
        self.assertIn("_launch=Meta+Shift+L", shortcuts)

    def test_quote_extra_modes(self) -> None:
        import subprocess
        quote_path = BIN_DIR / "layoffos-quote"
        for flag in ("--excuse", "--ooo"):
            out = subprocess.run(["bash", str(quote_path), flag], capture_output=True, text=True, check=True).stdout.strip()
            self.assertTrue(out, f"{flag} printed empty output")
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "installed"
            marker.touch()
            os.utime(marker, (1_000_000.0, 1_000_000.0))
            script = quote_path.read_text(encoding="utf-8").replace("/var/lib/layoffos/installed", str(marker))
            out = subprocess.run(["bash", "-c", script, "layoffos-quote", "--status"], capture_output=True, text=True, check=True).stdout.strip()
            self.assertIn("Days without a meeting:", out)

    def test_pill_status_extended_and_update_helpers(self) -> None:
        pill = _load_script("pill_status_ext_mod", LIB_DIR / "pill-status")
        upd_chk = _load_script("update_check_ext_mod", LIB_DIR / "update-check")
        updater = _load_script("layoffos_updater_ext_mod", BIN_DIR / "layoffos-updater")
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / "state"
            sysdir = Path(tmp) / "sys"
            sdir.mkdir()
            sysdir.mkdir()
            (sdir / "mode").write_text("chill\n", encoding="utf-8")
            (sdir / "performance").write_text("lite\n", encoding="utf-8")
            (sysdir / "humour-light").touch()
            (sysdir / "installed").touch()
            ext = pill.read_extended_status(sdir, sysdir)
            self.assertEqual(ext["mode"], "chill")
            self.assertTrue(ext["lite"])
            self.assertEqual(ext["humour"], "light")
            self.assertGreaterEqual(ext["days"], 0)
            (sysdir / "humour-light").unlink()
            (sysdir / "humour-off").touch()
            (sdir / "performance").unlink()
            (sdir / "battery-lite").touch()
            ext2 = pill.read_extended_status(sdir, sysdir)
            self.assertTrue(ext2["lite"])
            self.assertEqual(ext2["humour"], "off")

            seen = sdir / "updates-notified"
            seen.write_text("old-hash\n", encoding="utf-8")
            updater.write_pending_state(0, [], state_dir=sdir)
            self.assertFalse(seen.exists())
            self.assertEqual(json.loads((sdir / "pending-updates.json").read_text(encoding="utf-8"))["count"], 0)

        self.assertNotIn("0 from Arch Linux", upd_chk.format_notification_body(2, ["layoffos-base", "layoffos-keyring"]))
        self.assertIn("4 from Arch Linux", upd_chk.format_notification_body(5, ["layoffos-base"]))

    def test_qml_branding_and_plymouth_regressions(self) -> None:
        decor = (GLASS_DIR / "LayoffGlassDecor.qml").read_text(encoding="utf-8")
        self.assertIn("property int quipIndex: seed", decor)
        self.assertIn('where === "lock"', decor)
        sddm_main = (ROOT / "packages/layoffos-base/files/usr/share/sddm/themes/layoffos-sddm/Main.qml").read_text(encoding="utf-8")
        self.assertIn("glassDecor.capsLockMessage", sddm_main)
        mod = _load_script("apply_branding_multi_mod", LIB_DIR / "apply-branding")
        stock_multi = TestPlasmaScreenPatches.STOCK_LOCK.replace("DropShadow {", "MultiEffect {")
        patched = mod.patch_lock_screen_text(stock_multi)
        self.assertIsNotNone(patched)
        self.assertIn("LayoffGlassDecor {", patched)
        splash = (ROOT / "packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script").read_text(encoding="utf-8")
        self.assertIn("Math.Min(n, 20)", splash)
        self.assertIn("boot_progress = Math.Clamp(progress, 0, 1);", splash)
        self.assertIn('if (HUMOUR != "full") return;', splash)
        self.assertIn("TEXT_Y = Math.Min(", splash)

    def test_enable_updates_unowned_and_references(self) -> None:
        import subprocess
        src = (ROOT / "scripts/enable-updates.sh").read_text(encoding="utf-8")
        self.assertIn("60-layoffos-ioschedulers.rules", src)
        self.assertIn("layoffos-power-watch.service", src)
        unowned_line = next(l for l in src.splitlines() if l.startswith("unowned()"))
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "orphan"
            f.write_text("x", encoding="utf-8")
            missing = Path(tmp) / "does-not-exist"
            cmd = f"{unowned_line}\npacman() {{ return 1; }}\n! unowned '{missing}' && unowned '{f}'"
            res = subprocess.run(["bash", "-c", cmd], check=False)
            self.assertEqual(res.returncode, 0)

    def test_calamares_configs_and_order(self) -> None:
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        cal = ROOT / "profile/airootfs/etc/calamares"
        unpackfs = yaml.safe_load((cal / "modules/unpackfs.conf").read_text(encoding="utf-8"))
        self.assertEqual(unpackfs["unpack"][0]["source"], "/run/archiso/airootfs")
        self.assertEqual(unpackfs["unpack"][0]["sourcefs"], "file")
        dm = yaml.safe_load((cal / "modules/displaymanager.conf").read_text(encoding="utf-8"))
        self.assertIs(dm["basicSetup"], False)
        loc = yaml.safe_load((cal / "modules/locale.conf").read_text(encoding="utf-8"))
        self.assertIn("geoip.kde.org", loc["geoip"]["url"])
        wel = yaml.safe_load((cal / "modules/welcome.conf").read_text(encoding="utf-8"))
        self.assertIsInstance(wel.get("requirements"), dict)
        self.assertIn("internetCheckUrl", wel["requirements"])
        settings = yaml.safe_load((cal / "settings.conf").read_text(encoding="utf-8"))
        execs = [m for step in settings["sequence"] if "exec" in step for m in step["exec"]]
        self.assertLess(execs.index("contextualprocess"), execs.index("services-systemd"))
        self.assertIs(settings.get("disable-cancel-during-exec"), True)
        branding = yaml.safe_load((cal / "branding/layoffos/branding.desc").read_text(encoding="utf-8"))
        for key in ("strings", "images", "style"):
            self.assertIsInstance(branding.get(key), dict)
        self.assertIn("windowSize", branding)

    def test_site_html_integrity(self) -> None:
        for name in ("index.html", "install.html"):
            html = (ROOT / "site" / name).read_text(encoding="utf-8")
            self.assertNotIn("> layoffos.iso", html, name)
            self.assertNotIn("build-5", html, name)
            self.assertIn("--faint: #858592", html, name)
            self.assertIn("https://tamiz-uddin.github.io/layoffos/images/desktop.jpg", html, name)
            self.assertIn("skip-link", html, name)

    def test_pre_session_low_end_detection(self) -> None:
        import performance_profile as pp
        gib = 1024 * 1024
        with tempfile.TemporaryDirectory() as tmp:
            drm = Path(tmp) / "drm"
            drm.mkdir()
            # No DRM cards -> False
            self.assertFalse(pp.detect_drm_software(drm))
            self.assertEqual(pp.detect_low_end_pre_session(mem_kib=16 * gib, cpus=8, drm_dir=drm), (False, ""))
            # Low RAM and low CPU trigger Lite even without DRM cards
            self.assertTrue(pp.detect_low_end_pre_session(mem_kib=4 * gib, cpus=8, drm_dir=drm)[0])
            self.assertTrue(pp.detect_low_end_pre_session(mem_kib=16 * gib, cpus=2, drm_dir=drm)[0])
            # bochs-drm without renderD* -> software DRM
            card0_dev = drm / "card0" / "device"
            card0_dev.mkdir(parents=True)
            (card0_dev / "uevent").write_text("DRIVER=bochs-drm\n", encoding="utf-8")
            self.assertTrue(pp.detect_drm_software(drm))
            self.assertTrue(pp.detect_low_end_pre_session(mem_kib=16 * gib, cpus=8, drm_dir=drm)[0])
            self.assertEqual(
                pp.detect_low_end_pre_session(
                    pp.PerfConfig(detect_software_rendering=False),
                    mem_kib=16 * gib, cpus=8, drm_dir=drm,
                ),
                (False, ""),
            )
            # simpledrm even with renderD128 -> software DRM
            (drm / "renderD128").mkdir()
            (card0_dev / "uevent").write_text("DRIVER=simpledrm\n", encoding="utf-8")
            self.assertTrue(pp.detect_drm_software(drm))
            # Hardware driver (i915) with renderD128 -> stays deferred (False, "")
            (card0_dev / "uevent").write_text("DRIVER=i915\n", encoding="utf-8")
            self.assertFalse(pp.detect_drm_software(drm))
            self.assertEqual(pp.detect_low_end_pre_session(mem_kib=16 * gib, cpus=8, drm_dir=drm), (False, ""))

    def test_plymouth_script_is_ascii_only(self) -> None:
        script = ROOT / "packages/layoffos-base/files/usr/share/plymouth/themes/layoffos-splash/layoffos-splash.script"
        for lineno, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
            bad = [c for c in line if ord(c) > 127]
            self.assertEqual(bad, [], f"Non-ASCII characters on line {lineno}: {line}")

    def test_customize_airootfs_rebuilds_fontconfig_before_mkinitcpio(self) -> None:
        text = (ROOT / "profile/airootfs/root/customize_airootfs.sh").read_text(encoding="utf-8")
        self.assertIn("fc-cache -fs", text)
        self.assertIn("mkinitcpio -P", text)
        self.assertLess(text.index("fc-cache -fs"), text.index("mkinitcpio -P"))

    def test_syslinux_layout_avoids_splash_overlap(self) -> None:
        import re
        head = (ROOT / "profile/syslinux/archiso_head.cfg").read_text(encoding="utf-8")
        self.assertIn("MENU ROWS 6", head)
        self.assertIn("MENU VSHIFT 12", head)
        self.assertIn("MENU TIMEOUTROW 12", head)
        self.assertIn("MENU HELPMSGROW 13", head)
        for cfg_name in ("archiso_sys-linux.cfg", "archiso_tail.cfg"):
            content = (ROOT / "profile/syslinux" / cfg_name).read_text(encoding="utf-8")
            for block in re.findall(r"TEXT HELP\n(.*?)\nENDTEXT", content, re.S):
                lines = [ln for ln in block.splitlines() if ln.strip()]
                self.assertLessEqual(len(lines), 1, f"{cfg_name}: multi-line TEXT HELP block: {block!r}")

    def test_ask_hides_horizontal_scrollbar_and_glass_styles_it(self) -> None:
        ask_src = (ROOT / "packages/layoffos-base/files/usr/bin/layoffos-ask").read_text(encoding="utf-8")
        glass_src = (ROOT / "packages/layoffos-base/files/usr/lib/layoffos/glass_ui.py").read_text(encoding="utf-8")
        self.assertIn("ScrollBarAlwaysOff", ask_src)
        self.assertIn("ElideRight", ask_src)
        self.assertIn("QScrollBar:horizontal", glass_src)
        try:
            from PyQt6.QtCore import Qt
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            return
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        mod = _load_script("layoffos_ask_scrollbar_mod", BIN_DIR / "layoffos-ask")
        with mock.patch.object(mod.threading, "Thread"):
            win = mod.AskWindow()
        try:
            self.assertEqual(win.suggestions.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.assertEqual(win.suggestions.textElideMode(), Qt.TextElideMode.ElideRight)
        finally:
            win.close()


if __name__ == "__main__":
    unittest.main()
