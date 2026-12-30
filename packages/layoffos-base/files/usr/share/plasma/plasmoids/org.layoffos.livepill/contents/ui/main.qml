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
    property bool liteActive: false
    property int daysFree: -1
    property string humourLevel: "full"

    readonly property bool hasPlayer: Boolean(mprisModel.currentPlayer)
    readonly property string trackTitle: hasPlayer && mprisModel.currentPlayer.track ? mprisModel.currentPlayer.track : ""
    readonly property bool isPlaying: hasPlayer && mprisModel.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing

    readonly property string statusText: {
        if (root.ghostActive) return "Ghost Mode"
        if (root.trackTitle !== "") return root.trackTitle
        if (root.activeMode === "deepwork") return "Deep Work"
        if (root.activeMode === "presentation") return "Presentation"
        if (root.activeMode === "chill") return "Chill Mode"
        if (root.pendingUpdates > 0) return root.pendingUpdates + (root.pendingUpdates === 1 ? " update" : " updates")
        if (root.liteActive) return "Layoff OS · Lite"
        if (root.humourLevel === "full" && root.daysFree >= 0) return "Day " + root.daysFree + " · 0 meetings"
        return "Layoff OS · Golden Gate"
    }

    readonly property color dotColor: {
        if (root.ghostActive) return "#bf5af2"
        if (root.isPlaying) return "#30d158"
        if (root.activeMode !== "normal") return "#64d2ff"
        if (root.pendingUpdates > 0) return "#ffd60a"
        if (root.liteActive) return "#f2c48d"
        return "#d8955f"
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
                    if (typeof parsed.lite === "boolean") root.liteActive = parsed.lite
                    if (typeof parsed.days === "number") root.daysFree = parsed.days
                    if (typeof parsed.humour === "string") root.humourLevel = parsed.humour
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
        const cmd = "/usr/lib/layoffos/pill-status --extended"
        statusSource.disconnectSource(cmd)
        statusSource.connectSource(cmd)
    }

    function runAction(cmd) {
        actionSource.connectSource(cmd)
    }

    Component.onCompleted: refreshStatus()
    onExpandedChanged: if (expanded) refreshStatus()

    Timer {
        interval: 30000
        running: true
        repeat: true
        onTriggered: root.refreshStatus()
    }

    preferredRepresentation: compactRepresentation

    compactRepresentation: Item {
        id: pillWrapper
        readonly property real pillWidth: Math.max(146, Math.min(280, row.implicitWidth + 24))
        implicitWidth: pillWidth
        implicitHeight: 22
        Layout.preferredWidth: pillWidth
        Layout.minimumWidth: 120
        Layout.preferredHeight: 22

        Rectangle {
            id: pill
            anchors.centerIn: parent
            width: Math.min(parent.width, pillWrapper.pillWidth)
            height: Math.min(parent.height, 22)
            radius: height / 2
            color: pillArea.containsMouse ? Qt.rgba(0.14, 0.15, 0.20, 0.62) : Qt.rgba(0.10, 0.11, 0.15, 0.42)
            border.width: 1
            border.color: pillArea.containsMouse ? Qt.rgba(0.95, 0.77, 0.55, 0.62) : Qt.rgba(1, 1, 1, 0.22)

            Behavior on width {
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
                Accessible.role: Accessible.Button
                Accessible.name: "Layoff OS Live Capsule: " + root.statusText
                onClicked: root.expanded = !root.expanded
            }
        }
    }

    fullRepresentation: Item {
        implicitWidth: 344
        implicitHeight: popupLayout.implicitHeight + 28
        Layout.preferredWidth: 344
        Layout.preferredHeight: popupLayout.implicitHeight + 28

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
                readonly property string ooo: (root.humourLevel !== "off" && root.daysFree >= 0) ? (" · Day " + root.daysFree + " OOO") : ""
                text: root.hasPlayer && mprisModel.currentPlayer.artist
                    ? mprisModel.currentPlayer.artist
                    : ("Mode: " + root.modeLabel + (root.liteActive ? " · Lite" : "") + (root.ghostActive ? " · Privacy ON" : "") + ooo)
                color: "#ebebf5"
                opacity: 0.78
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
                    enabled: root.hasPlayer && mprisModel.currentPlayer.canGoPrevious
                    onClicked: if (mprisModel.currentPlayer) mprisModel.currentPlayer.Previous()
                }
                PlasmaComponents.Button {
                    icon.name: root.isPlaying ? "media-playback-pause" : "media-playback-start"
                    enabled: root.hasPlayer && (mprisModel.currentPlayer.canPlay || mprisModel.currentPlayer.canPause)
                    onClicked: if (mprisModel.currentPlayer) mprisModel.currentPlayer.PlayPause()
                }
                PlasmaComponents.Button {
                    icon.name: "media-skip-forward"
                    enabled: root.hasPlayer && mprisModel.currentPlayer.canGoNext
                    onClicked: if (mprisModel.currentPlayer) mprisModel.currentPlayer.Next()
                }
            }

            GridLayout {
                columns: 2
                columnSpacing: 6
                rowSpacing: 6
                Layout.fillWidth: true
                PlasmaComponents.Button {
                    text: "Normal"
                    highlighted: root.activeMode === "normal"
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-mode normal")
                }
                PlasmaComponents.Button {
                    text: "Deep Work"
                    highlighted: root.activeMode === "deepwork"
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-mode deepwork")
                }
                PlasmaComponents.Button {
                    text: "Presentation"
                    highlighted: root.activeMode === "presentation"
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-mode presentation")
                }
                PlasmaComponents.Button {
                    text: "Chill"
                    highlighted: root.activeMode === "chill"
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-mode chill")
                }
            }

            RowLayout {
                spacing: 6
                Layout.fillWidth: true
                PlasmaComponents.Button {
                    text: root.ghostActive ? "Disable Ghost" : "Ghost Mode"
                    highlighted: root.ghostActive
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-ghost")
                }
                PlasmaComponents.Button {
                    text: root.liteActive ? "Full Mode" : "Lite Mode"
                    highlighted: root.liteActive
                    Layout.fillWidth: true
                    onClicked: root.runAction("/usr/bin/layoffos-performance toggle")
                }
            }

            RowLayout {
                spacing: 6
                Layout.fillWidth: true
                PlasmaComponents.Button {
                    text: "Layoff Lounge"
                    Layout.fillWidth: true
                    onClicked: {
                        root.runAction("setsid -f /usr/bin/layoffos-hub >/dev/null 2>&1")
                        root.expanded = false
                    }
                }
                PlasmaComponents.Button {
                    text: "Ask Layoff"
                    Layout.fillWidth: true
                    onClicked: {
                        root.runAction("setsid -f /usr/bin/layoffos-ask >/dev/null 2>&1")
                        root.expanded = false
                    }
                }
                PlasmaComponents.Button {
                    visible: root.pendingUpdates > 0
                    text: "Update (" + root.pendingUpdates + ")"
                    highlighted: true
                    onClicked: {
                        root.runAction("setsid -f /usr/bin/layoffos-updater >/dev/null 2>&1")
                        root.expanded = false
                    }
                }
            }
        }
    }
}
