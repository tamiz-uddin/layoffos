/*
    Layoff OS line on the logout screen, above Plasma's own buttons.
    Plain text only: it takes no clicks, so the screen works as before.
*/
import QtQuick
import "Jokes.js" as Jokes

Item {
    id: root
    anchors.fill: parent
    property alias systemFolder: env.systemFolder

    LayoffEnv {
        id: env
        readUserState: false
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(parent.height * 0.2)
        width: Math.min(parent.width - 48, 720)
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        visible: env.ready && text !== ""
        text: Jokes.logoutLine(env.humour, Math.floor(Math.random() * 1000))
        color: "#f2c48d"
        font.pixelSize: 22
        font.italic: true
        style: Text.Raised
        styleColor: "#aa000000"
        Accessible.role: Accessible.StaticText
        Accessible.name: text
    }
}
