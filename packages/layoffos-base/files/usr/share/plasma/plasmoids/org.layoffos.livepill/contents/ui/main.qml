pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.plasma5support as Support

PlasmoidItem {
    id: root

    Mpris.Mpris2Model {
        id: mprisModel
    }

    property string activeMode: "normal"
    property bool ghostActive: false
    property int pendingUpdates: 0

    readonly property bool hasPlayer: mprisModel.currentPlayer !== null
    readonly property string trackTitle: hasPlayer && mprisModel.currentPlayer.track ? mprisModel.currentPlayer.track : ""
    readonly property bool isPlaying: hasPlayer && mprisModel.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing

    readonly property string statusText: {
        if (root.ghostActive) return "Ghost Mode"
        if (root.trackTitle !== "") return root.trackTitle
        if (root.activeMode === "deepwork") return "Deep Work"
        if (root.activeMode === "presentation") return "Presentation"
        if (root.activeMode === "chill") return "Chill Mode"
        if (root.pendingUpdates > 0) return root.pendingUpdates + (root.pendingUpdates === 1 ? " update" : " updates")
        return "Layoff OS · Golden Gate"
    }

    readonly property color dotColor: {
        if (root.ghostActive) return "#bf5af2"
        if (root.isPlaying) return "#30d158"
        if (root.activeMode !== "normal") return "#64d2ff"
        if (root.pendingUpdates > 0) return "#ffd60a"
        return "#0a84ff"
    }

    readonly property string modeLabel: {
        if (root.activeMode === "deepwork") return "Deep Work"
        if (root.activeMode === "presentation") return "Presentation"
        if (root.activeMode === "chill") return "Chill"
        return "Normal"
    }

    Support.DataSource {
        id: statusSource
        engine: "executable"
        onNewData: function(sourceName, data) {
            const out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out !== "") {
                try {
                    const parsed = JSON.parse(out)
                    if (typeof parsed.mode === "string") root.activeMode = parsed.mode
                    if (typeof parsed.ghost === "boolean") root.ghostActive = parsed.ghost
                    if (typeof parsed.updates === "number") root.pendingUpdates = parsed.updates
                } catch (e) {
                }
            }
            disconnectSource(sourceName)
        }
    }

    Support.DataSource {
        id: actionSource
        engine: "executable"
        onNewData: function(sourceName, _data) {
            disconnectSource(sourceName)
            root.refreshStatus()
        }
    }

    function refreshStatus() {
        statusSource.connectSource("/usr/lib/layoffos/pill-status")
    }

    function runAction(cmd) {
        actionSource.connectSource(cmd)
    }

    Component.onCompleted: refreshStatus()
    onExpandedChanged: if (expanded) refreshStatus()

    // Each refresh starts a process, so poll slowly. The pill refreshes at
    // once after its own actions and when opened; changes made elsewhere
    // (Modes app, update check) show within this interval.
    Timer {
        interval: 30000
        running: true
        repeat: true
        onTriggered: root.refreshStatus()
    }

    preferredRepresentation: compactRepresentation

    compactRepresentation: Rectangle {
        id: pill
        implicitWidth: Math.max(146, Math.min(280, row.implicitWidth + 24))
        implicitHeight: 22
        radius: 11
        color: pillArea.containsMouse ? Qt.rgba(0.14, 0.15, 0.20, 0.54) : Qt.rgba(0.10, 0.11, 0.15, 0.36)
        border.width: 1
        border.color: pillArea.containsMouse ? Qt.rgba(1, 1, 1, 0.42) : Qt.rgba(1, 1, 1, 0.22)

        Behavior on implicitWidth {
            NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
        }
        Behavior on color {
            ColorAnimation { duration: 140 }
        }
        Behavior on border.color {
            ColorAnimation { duration: 140 }
        }

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 6

            Rectangle {
                Layout.preferredWidth: 7
                Layout.preferredHeight: 7
                radius: 3.5
                color: root.dotColor
            }

            PlasmaComponents.Label {
                text: root.statusText
                color: "#f5f5f7"
                font.family: "Inter"
                font.pixelSize: 11
                font.weight: Font.Medium
                elide: Text.ElideRight
                Layout.maximumWidth: 220
            }
        }

        MouseArea {
            id: pillArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.expanded = !root.expanded
        }
    }

    fullRepresentation: Item {
        implicitWidth: 320
        implicitHeight: popupLayout.implicitHeight + 28

        ColumnLayout {
            id: popupLayout
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 14
            spacing: 10

            PlasmaComponents.Label {
                text: root.trackTitle !== "" ? root.trackTitle : (root.ghostActive ? "Ghost Mode Active" : "Layoff OS Live Capsule")
                color: "#f5f5f7"
                font.family: "Inter"
                font.pixelSize: 13
                font.bold: true
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            PlasmaComponents.Label {
                text: root.hasPlayer && mprisModel.currentPlayer.artist
                    ? mprisModel.currentPlayer.artist
                    : ("Mode: " + root.modeLabel + (root.ghostActive ? " · Privacy ON" : ""))
                color: "#ebebf5"
                opacity: 0.72
                font.family: "Inter"
                font.pixelSize: 11
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            RowLayout {
                visible: root.hasPlayer
                spacing: 8
                PlasmaComponents.Button {
                    icon.name: "media-skip-backward"
                    onClicked: mprisModel.currentPlayer.Previous()
                }
                PlasmaComponents.Button {
                    icon.name: root.isPlaying ? "media-playback-pause" : "media-playback-start"
                    onClicked: mprisModel.currentPlayer.PlayPause()
                }
                PlasmaComponents.Button {
                    icon.name: "media-skip-forward"
                    onClicked: mprisModel.currentPlayer.Next()
                }
            }

            RowLayout {
                spacing: 6
                Layout.fillWidth: true
                PlasmaComponents.Button {
                    text: "Normal"
                    checked: root.activeMode === "normal"
                    onClicked: root.runAction("/usr/bin/layoffos-mode normal")
                }
                PlasmaComponents.Button {
                    text: "Deep Work"
                    checked: root.activeMode === "deepwork"
                    onClicked: root.runAction("/usr/bin/layoffos-mode deepwork")
                }
                PlasmaComponents.Button {
                    text: "Chill"
                    checked: root.activeMode === "chill"
                    onClicked: root.runAction("/usr/bin/layoffos-mode chill")
                }
            }

            RowLayout {
                spacing: 6
                Layout.fillWidth: true
                PlasmaComponents.Button {
                    text: root.ghostActive ? "Disable Ghost" : "Ghost Mode"
                    checked: root.ghostActive
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-ghost")
                }
                PlasmaComponents.Button {
                    visible: root.pendingUpdates > 0
                    text: "Update (" + root.pendingUpdates + ")"
                    onClicked: {
                        root.runAction("/usr/bin/layoffos-updater")
                        root.expanded = false
                    }
                }
            }
        }
    }
}
