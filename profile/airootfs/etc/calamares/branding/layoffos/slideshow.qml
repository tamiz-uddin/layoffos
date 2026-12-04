import QtQuick 2.15

Rectangle {
    id: root
    width: 800
    height: 600
    gradient: Gradient {
        GradientStop { position: 0.0; color: "#0d1117" }
        GradientStop { position: 0.6; color: "#1b2735" }
        GradientStop { position: 1.0; color: "#2c5364" }
    }
    Column {
        anchors.centerIn: parent
        spacing: 16
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Layoff OS"
            color: "#ffffff"
            font.pixelSize: 56
            font.bold: true
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Golden Gate Liquid Glass on Arch Linux  ·  by Tamiz Uddin  ·  tamiz.pro"
            color: "#9fb3c8"
            font.pixelSize: 18
        }
    }
}
