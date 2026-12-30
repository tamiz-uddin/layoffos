pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: root

    readonly property string defaultWallpaper: "file:///usr/share/wallpapers/MacGoldenGate/contents/images_dark/4480x3088.jpg"

    property alias cfg_EnableAnimations: animCheck.checked
    property bool cfg_EnableAnimationsDefault: false
    property alias cfg_ShowPaperPlane: planeCheck.checked
    property bool cfg_ShowPaperPlaneDefault: true
    property alias cfg_Image: imageField.text
    property string cfg_ImageDefault: defaultWallpaper

    RowLayout {
        Kirigami.FormData.label: "Wallpaper image:"
        Layout.fillWidth: true
        QQC2.TextField {
            id: imageField
            Layout.fillWidth: true
            placeholderText: root.defaultWallpaper
        }
        QQC2.Button {
            text: "Reset"
            onClicked: imageField.text = root.defaultWallpaper
        }
    }

    QQC2.CheckBox {
        id: animCheck
        Kirigami.FormData.label: "Living Glass:"
        text: "Enable breathing copper glow and starlight"
    }

    QQC2.Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        opacity: 0.7
        text: "Animations redraw the desktop continuously and use more power."
    }

    QQC2.CheckBox {
        id: planeCheck
        text: "Show periodic pink-slip paper aeroplane"
        enabled: animCheck.checked
    }
}
