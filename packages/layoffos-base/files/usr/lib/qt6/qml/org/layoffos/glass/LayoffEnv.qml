/*
    Layoff OS settings the lock, login, splash and logout screens need.

    QML cannot read files, so this lists two folders instead:
      /var/lib/layoffos           humour-light or humour-off, written by
                                  `layoffos-config apply` from
                                  /etc/layoffos/layoffos.conf; and the file
                                  `installed`, dated by the installer
      ~/.local/state/layoffos     performance-prev.json or battery-lite while
                                  the Lite profile is in effect

    A missing folder means the defaults: full humour, Full profile.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtCore
import Qt.labs.folderlistmodel

Item {
    id: env
    visible: false

    // "full", "light" or "off".
    property string humour: "full"
    // True once the folders were read, or after a second if they cannot be.
    property bool systemReady: false
    property bool userReady: false
    property bool ready: false
    property var installedAt: null
    property bool lite: false
    // Where the system markers are (tests point this elsewhere).
    property string systemFolder: "file:///var/lib/layoffos"
    // Read the user's Lite state (not for the login screen, which runs as sddm).
    property bool readUserState: true

    readonly property int daysSinceInstall: installedAt && !isNaN(installedAt.getTime())
        ? Math.max(0, Math.floor((Date.now() - installedAt.getTime()) / 86400000)) : -1
    // Decorative motion: off in Lite and when humour is not "full".
    readonly property bool motion: ready && !lite && humour === "full"

    function _syncReady(): void {
        if (systemReady && (!readUserState || userReady))
            ready = true;
    }

    function _readSystem(): void {
        if (systemFiles.status !== FolderListModel.Ready)
            return;
        let level = "full";
        let installed = null;
        for (let i = 0; i < systemFiles.count; i++) {
            const name = String(systemFiles.get(i, "fileName"));
            if (name === "humour-off")
                level = "off";
            else if (name === "humour-light" && level !== "off")
                level = "light";
            else if (name === "installed")
                installed = systemFiles.get(i, "fileModified");
        }
        humour = level;
        installedAt = installed;
        systemReady = true;
        _syncReady();
    }

    function _readUser(): void {
        if (userFiles.status === FolderListModel.Ready) {
            lite = userFiles.count > 0;
            userReady = true;
            _syncReady();
        }
    }

    FolderListModel {
        id: systemFiles
        folder: env.systemFolder
        nameFilters: ["humour-*", "installed"]
        showDirs: false
        onStatusChanged: env._readSystem()
        onCountChanged: env._readSystem()
    }

    FolderListModel {
        id: userFiles
        folder: env.readUserState
            ? StandardPaths.writableLocation(StandardPaths.GenericStateLocation) + "/layoffos" : ""
        nameFilters: ["performance-prev.json", "battery-lite"]
        showDirs: false
        onStatusChanged: env._readUser()
        onCountChanged: env._readUser()
    }

    Timer {
        interval: 1000
        running: !env.ready
        onTriggered: env.ready = true
    }
}
