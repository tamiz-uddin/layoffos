pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: root

    property alias cfg_EnableAnimations: animCheck.checked
    property bool cfg_EnableAnimationsDefault: true
    property alias cfg_ShowPaperPlane: planeCheck.checked
    property bool cfg_ShowPaperPlaneDefault: true
    property string cfg_Image: ""
    property string cfg_ImageDefault: ""

    QQC2.CheckBox {
        id: animCheck
        Kirigami.FormData.label: "Living Glass:"
        text: "Enable breathing copper glow and starlight"
    }

    QQC2.CheckBox {
        id: planeCheck
        text: "Show periodic pink-slip paper aeroplane"
        enabled: animCheck.checked
    }
}
