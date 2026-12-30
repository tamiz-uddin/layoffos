// "Click wallpaper to reveal desktop" for KDE Plasma 6 KWin

let prevWasNormal = false;
let prevWasFullscreen = false;
let lastWindowRemovedAt = 0;

function isVisibleNormalWindow(w) {
    if (!w || w.desktopWindow || w.dock || w.skipTaskbar || w.minimized || !w.minimizable) {
        return false;
    }
    const curDesktop = typeof workspace.currentDesktopForScreen === "function"
        ? workspace.currentDesktopForScreen(w.output)
        : workspace.currentDesktop;
    const onDesktop = w.onAllDesktops || !w.desktops || !w.desktops.length ||
        w.desktops.includes(curDesktop);
    const onActivity = !w.activities || !w.activities.length ||
        w.activities.includes(workspace.currentActivity);
    return onDesktop && onActivity;
}

function hasVisibleWindows() {
    for (const w of workspace.windowList()) {
        if (isVisibleNormalWindow(w)) {
            return true;
        }
    }
    return false;
}

workspace.windowRemoved.connect((w) => {
    if (w && !w.desktopWindow && !w.dock) {
        lastWindowRemovedAt = Date.now();
    }
});

workspace.windowActivated.connect((w) => {
    if (!w) {
        return;
    }

    if (w.desktopWindow) {
        const justClosed = (Date.now() - lastWindowRemovedAt) < 350;
        if (!justClosed && !prevWasFullscreen) {
            if (workspace.showingDesktop) {
                workspace.showingDesktop = false;
            } else if (prevWasNormal && hasVisibleWindows()) {
                workspace.showingDesktop = true;
            }
        }
        prevWasNormal = false;
        prevWasFullscreen = false;
        return;
    }

    if (w.dock || w.popupWindow || w.tooltip || w.notification || w.onScreenDisplay) {
        prevWasNormal = false;
        prevWasFullscreen = false;
        return;
    }

    prevWasNormal = Boolean(w.normalWindow || w.minimizable);
    prevWasFullscreen = Boolean(w.fullScreen);
});
