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
                "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/lockscreen",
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
            (root / "usr/share/plasma/look-and-feel/org.kde.mac-tahoe-liquid-kde.dark/contents/lockscreen/LockScreen.qml").write_text(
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
                (root / "usr/share/plasma/look-and-feel/org.kde.breezedark.desktop/contents/lockscreen/LockScreen.qml").is_file()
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
            if rel_name == "kscreenlockerrc":
                continue  # not shipped in skel; written by theme-sync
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


if __name__ == "__main__":
    unittest.main()
