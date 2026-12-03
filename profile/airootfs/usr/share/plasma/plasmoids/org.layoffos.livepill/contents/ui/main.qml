import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.private.mpris as Mpris
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    Mpris.Mpris2Model {
        id: mprisModel
    }

    readonly property bool hasPlayer: mprisModel.currentPlayer !== null
    readonly property string trackTitle: hasPlayer && mprisModel.currentPlayer.track ? mprisModel.currentPlayer.track : ""
    readonly property bool isPlaying: hasPlayer && mprisModel.currentPlayer.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property bool isDarkText: Kirigami.Theme.textColor.r * 0.2126 + Kirigami.Theme.textColor.g * 0.7152 + Kirigami.Theme.textColor.b * 0.0722 < 0.5

    preferredRepresentation: compactRepresentation

    compactRepresentation: Rectangle {
        id: pill
        implicitWidth: Math.max(146, Math.min(290, row.implicitWidth + 24))
        implicitHeight: 24
        radius: 12
        color: root.isDarkText ? Qt.rgba(1, 1, 1, 0.36) : Qt.rgba(0.11, 0.12, 0.16, 0.56)
        border.width: 1
        border.color: root.isDarkText ? Qt.rgba(1, 1, 1, 0.65) : Qt.rgba(1, 1, 1, 0.22)

        Behavior on implicitWidth {
            NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
        }

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 6

            Rectangle {
                width: 8
                height: 8
                radius: 4
                color: root.isPlaying ? "#30d158" : "#0a84ff"
            }

            PlasmaComponents.Label {
                text: root.trackTitle !== "" ? root.trackTitle : "Layoff OS · Golden Gate"
                font.family: "SF Pro Text"
                font.pixelSize: 11
                font.weight: Font.Medium
                elide: Text.ElideRight
                Layout.maximumWidth: 230
            }
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            onEntered: pill.border.color = root.isDarkText ? Qt.rgba(1, 1, 1, 0.85) : Qt.rgba(1, 1, 1, 0.38)
            onExited: pill.border.color = root.isDarkText ? Qt.rgba(1, 1, 1, 0.65) : Qt.rgba(1, 1, 1, 0.22)
            onClicked: root.expanded = !root.expanded
        }
    }

    fullRepresentation: Item {
        implicitWidth: 300
        implicitHeight: 156

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 14
            spacing: 10

            PlasmaComponents.Label {
                text: root.trackTitle !== "" ? root.trackTitle : "Layoff OS Live Capsule"
                font.family: "SF Pro Text"
                font.pixelSize: 13
                font.bold: true
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            PlasmaComponents.Label {
                text: root.hasPlayer && mprisModel.currentPlayer.artist ? mprisModel.currentPlayer.artist : "Golden Gate · Tamiz Uddin (tamiz.pro)"
                opacity: 0.72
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
        }
    }
}
