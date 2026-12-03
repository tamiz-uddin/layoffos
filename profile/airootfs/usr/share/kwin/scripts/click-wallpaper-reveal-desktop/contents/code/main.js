// macOS-style "Click wallpaper to reveal desktop" for KDE Plasma 6.8 KWin

let prevWasNormal = false;
let lastWindowRemovedAt = 0;

function isVisibleNormalWindow(w) {
    if (!w || w.desktopWindow || w.dock || w.skipTaskbar || w.minimized || !w.minimizable) {
        return false;
    }
    const onDesktop = !w.desktops.length ||
        w.desktops.includes(workspace.currentDesktopForScreen(w.output));
    const onActivity = !w.activities.length ||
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
        if (prevWasNormal && !justClosed && !workspace.showingDesktop && hasVisibleWindows()) {
            workspace.showingDesktop = true;
        }
        prevWasNormal = false;
        return;
    }

    if (w.dock || w.popupWindow || w.tooltip || w.notification || w.onScreenDisplay) {
        prevWasNormal = false;
        return;
    }

    prevWasNormal = Boolean(w.normalWindow || w.minimizable);
});
