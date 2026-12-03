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

    preferredRepresentation: compactRepresentation

    compactRepresentation: Rectangle {
        id: pill
        implicitWidth: Math.max(140, Math.min(280, row.implicitWidth + 22))
        implicitHeight: 24
        radius: 12
        color: Kirigami.Theme.textColor.r < 0.5 ? Qt.rgba(0, 0, 0, 0.10) : Qt.rgba(1, 1, 1, 0.14)
        border.width: 1
        border.color: Kirigami.Theme.textColor.r < 0.5 ? Qt.rgba(0, 0, 0, 0.14) : Qt.rgba(1, 1, 1, 0.22)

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
                Layout.maximumWidth: 220
            }
        }

        MouseArea {
            anchors.fill: parent
            onClicked: root.expanded = !root.expanded
        }
    }

    fullRepresentation: Item {
        implicitWidth: 290
        implicitHeight: 150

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
