// Layoff OS Fullscreen Focus.
//
// The liquid glass and rounded corner effects draw over every window. While a
// fullscreen app (game, video) is the active window they cost GPU time for
// nothing and stop KWin from showing the app directly (direct scan-out).
// Unload them while a fullscreen window is active and load them again after.
// Only effects that were loaded are touched, so Lite mode and the user's own
// effect settings are respected; nothing is written to the configuration.

const HEAVY_EFFECTS = ["liquidglass", "kwin4_effect_shapecorners"];
const SERVICE = "org.kde.KWin";
const PATH = "/Effects";
const IFACE = "org.kde.kwin.Effects";

let paused = false;
let pauseGen = 0;
let unloaded = [];

function fullscreenActive() {
    const w = workspace.activeWindow;
    return !!w && w.fullScreen && !w.desktopWindow && !w.dock;
}

function pause() {
    const myGen = ++pauseGen;
    unloaded = [];
    HEAVY_EFFECTS.forEach(function (effect) {
        callDBus(SERVICE, PATH, IFACE, "isEffectLoaded", effect, function (loaded) {
            // The state may have changed while waiting for the answer.
            if (loaded && paused && myGen === pauseGen && !unloaded.includes(effect)) {
                unloaded.push(effect);
                callDBus(SERVICE, PATH, IFACE, "unloadEffect", effect);
            }
        });
    });
}

function resume() {
    pauseGen++;
    unloaded.forEach(function (effect) {
        callDBus(SERVICE, PATH, IFACE, "loadEffect", effect);
    });
    unloaded = [];
}

function update() {
    const want = fullscreenActive();
    if (want === paused) {
        return;
    }
    paused = want;
    if (paused) {
        pause();
    } else {
        resume();
    }
}

function watch(window) {
    if (!window || window.desktopWindow || window.dock || window.popupWindow) {
        return;
    }
    window.fullScreenChanged.connect(update);
}

workspace.windowList().forEach(watch);
workspace.windowAdded.connect(watch);
workspace.windowActivated.connect(update);
workspace.windowRemoved.connect(update);
update();
