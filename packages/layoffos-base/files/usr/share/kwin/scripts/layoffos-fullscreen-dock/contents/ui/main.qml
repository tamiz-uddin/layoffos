/*
    Layoff OS Fullscreen Dock.

    KWin keeps an auto-hiding panel hidden while a fullscreen window is
    active: it blocks the panel's screen edge, and the panel's layer is below
    the active fullscreen window. So an auto-hiding dock never comes back in a
    fullscreen app.

    This script watches the pointer. When it rests on the bottom edge of a
    screen for DWELL_MS while a fullscreen window is active there, and an
    auto-hiding panel on that screen is hidden, the script hands the focus
    to the desktop. The fullscreen window is then no longer "active
    fullscreen": KWin opens the edge again and the dock slides up over the
    app when the pointer keeps pushing down. When the dock hides again and
    nothing else was chosen, the fullscreen window gets the focus back.

    Cost: while the dock is shown, keys go to the desktop, not to the app.
*/
import QtQuick
import org.kde.kwin

Item {
    id: root

    readonly property int dwellMs: 450
    // Pixels from the bottom edge that count as "on the edge".
    readonly property int edgePx: 2

    // The fullscreen window we took the focus from, to give it back.
    property var parked: null
    property var parkedDock: null

    function activeFullscreen() {
        const w = Workspace.activeWindow;
        return w && w.fullScreen && !w.desktopWindow && !w.dock ? w : null;
    }

    function atBottomEdge(w) {
        const p = Workspace.cursorPos;
        const g = w.frameGeometry;
        return p.x >= g.x && p.x < g.x + g.width && p.y >= g.y + g.height - root.edgePx && p.y <= g.y + g.height;
    }

    // A hidden auto-hiding panel along the bottom of the window's screen.
    function hiddenDockBelow(w) {
        const g = w.frameGeometry;
        const list = Workspace.windowList();
        for (let i = 0; i < list.length; i++) {
            const d = list[i];
            if (!d.dock || !d.hidden || d.output !== w.output)
                continue;
            const dg = d.frameGeometry;
            if (dg.y + dg.height / 2 > g.y + g.height / 2)
                return d;
        }
        return null;
    }

    function desktopFor(w) {
        const list = Workspace.windowList();
        for (let i = 0; i < list.length; i++) {
            if (list[i].desktopWindow && list[i].output === w.output)
                return list[i];
        }
        return null;
    }

    function check() {
        const w = activeFullscreen();
        if (w && root.parked === null && atBottomEdge(w)) {
            if (!dwell.running)
                dwell.start();
        } else if (dwell.running) {
            dwell.stop();
        }
    }

    function reveal() {
        const w = activeFullscreen();
        if (!w || !atBottomEdge(w))
            return;
        const dock = hiddenDockBelow(w);
        const desktop = desktopFor(w);
        if (!dock || !desktop)
            return;
        root.parked = w;
        root.parkedDock = dock;
        Workspace.activeWindow = desktop;
    }

    function restore() {
        const w = root.parked;
        root.parked = null;
        root.parkedDock = null;
        // Only if the user did not pick something else from the dock.
        if (w && !w.deleted && Workspace.activeWindow && Workspace.activeWindow.desktopWindow)
            Workspace.activeWindow = w;
    }

    Timer {
        id: dwell
        interval: root.dwellMs
        onTriggered: root.reveal()
    }

    // The dock may need a moment to slide up after the focus moved; give
    // up waiting if it never shows, so the app is not left without focus.
    Timer {
        id: giveUp
        interval: 3000
        running: root.parked !== null && root.parkedDock !== null && root.parkedDock.hidden
        onTriggered: root.restore()
    }

    Connections {
        target: Workspace
        function onCursorPosChanged() { root.check(); }
        function onWindowActivated(window) {
            if (root.parked !== null && window && !window.desktopWindow
                    && !window.dock && !window.popupWindow && !window.tooltip) {
                // The user chose a window (from the dock or otherwise).
                root.parked = null;
                root.parkedDock = null;
            }
            root.check();
        }
        function onWindowRemoved(window) {
            if (window === root.parkedDock) {
                root.restore();
            } else if (window === root.parked) {
                root.parked = null;
                root.parkedDock = null;
            }
        }
    }

    Connections {
        target: root.parkedDock
        ignoreUnknownSignals: true
        function onHiddenChanged() {
            if (root.parkedDock && root.parkedDock.hidden)
                root.restore();
        }
    }
}
