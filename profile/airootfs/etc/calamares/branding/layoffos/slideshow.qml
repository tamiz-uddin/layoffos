import QtQuick 2.15

Rectangle {
    id: root
    width: 800
    height: 600
    color: "#090b10"

    property int currentSlide: 0
    readonly property var slides: [
        {
            "badge": "WELCOME TO LAYOFF OS",
            "title": "No Boss. No Stand-ups.\nJust Arch Linux.",
            "body": "Your calendar has been cleared indefinitely. Enjoy a fast KDE Plasma 6 Wayland desktop with zero Jira tickets."
        },
        {
            "badge": "GOLDEN GATE LIQUID GLASS",
            "title": "Premium Glass.\nZero Subscription.",
            "body": "Translucent panels, 22 px rounded corners, Kvantum & GTK4 dark styling — all included, no enterprise license required."
        },
        {
            "badge": "LIVEPILL & FOCUS MODES",
            "title": "Deep Work, Chill,\nor Ghost Mode.",
            "body": "Click the top-bar LivePill capsule anytime to pause notifications, warm up the screen, or vanish from session history."
        },
        {
            "badge": "ASK LAYOFF & DROPSHELF",
            "title": "Meta+Shift+Space\nBeats Every Meeting.",
            "body": "Launch apps, tune glass opacity, or solve quick math in Ask Layoff. Drag files onto DropShelf instead of pinging Slack."
        },
        {
            "badge": "LAYOFF LOUNGE & LITE MODE",
            "title": "Smart Performance.\nPeak Personality.",
            "body": "Press Meta+Shift+L for Layoff Lounge (excuses, OOO replies & humour levels). Lite mode and battery saver keep older laptops fast."
        },
        {
            "badge": "ALMOST DONE",
            "title": "Setting Up GRUB &\nSigned Updates.",
            "body": "Layoff OS updates cleanly with pacman -Syu. Grab a coffee — your severance workstation will be ready shortly."
        }
    ]

    // Deep night gradient backdrop
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#090b10" }
            GradientStop { position: 0.6; color: "#111522" }
            GradientStop { position: 1.0; color: "#181426" }
        }
    }

    // Breathing warm copper glow orb
    Rectangle {
        id: glowOrb
        width: 460
        height: 460
        radius: 230
        x: parent.width / 2 - width / 2
        y: 26
        opacity: 0.22
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#66d8955f" }
            GradientStop { position: 0.6; color: "#1af2c48d" }
            GradientStop { position: 1.0; color: "transparent" }
        }

        SequentialAnimation on scale {
            loops: Animation.Infinite
            NumberAnimation { from: 0.94; to: 1.08; duration: 3600; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.08; to: 0.94; duration: 3600; easing.type: Easing.InOutSine }
        }
    }

    // Floating mascot logo
    Image {
        id: mascot
        source: "product.png"
        width: 156
        height: 156
        fillMode: Image.PreserveAspectFit
        anchors.horizontalCenter: parent.horizontalCenter
        y: 64
        smooth: true

        SequentialAnimation on y {
            loops: Animation.Infinite
            NumberAnimation { from: 60; to: 72; duration: 2400; easing.type: Easing.InOutSine }
            NumberAnimation { from: 72; to: 60; duration: 2400; easing.type: Easing.InOutSine }
        }
    }

    // Translucent glass slide card
    Rectangle {
        id: card
        width: 640
        height: 232
        radius: 22
        anchors.horizontalCenter: parent.horizontalCenter
        y: 256
        color: "#18ffffff"
        border.width: 1
        border.color: "#38f2c48d"

        Column {
            id: slideContent
            anchors.centerIn: parent
            width: parent.width - 64
            spacing: 12

            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: badgeTxt.implicitWidth + 24
                height: 24
                radius: 12
                color: "#2ad8955f"
                border.width: 1
                border.color: "#66f2c48d"
                Text {
                    id: badgeTxt
                    anchors.centerIn: parent
                    text: root.slides[root.currentSlide].badge
                    color: "#f2c48d"
                    font.pixelSize: 11
                    font.bold: true
                    font.letterSpacing: 1.4
                }
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: root.slides[root.currentSlide].title
                color: "#f5f5f7"
                font.pixelSize: 30
                font.bold: true
                lineHeight: 1.15
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: root.slides[root.currentSlide].body
                color: "#c7cedb"
                font.pixelSize: 15
                lineHeight: 1.35
            }
        }
    }

    // Slide progress pills
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 518
        spacing: 8
        Repeater {
            model: root.slides.length
            Rectangle {
                width: index === root.currentSlide ? 26 : 8
                height: 8
                radius: 4
                color: index === root.currentSlide ? "#f2c48d" : "#44ffffff"
                Behavior on width { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
            }
        }
    }

    SequentialAnimation {
        id: slideTransition
        NumberAnimation { target: slideContent; property: "opacity"; from: 1.0; to: 0.0; duration: 220 }
        ScriptAction {
            script: root.currentSlide = (root.currentSlide + 1) % root.slides.length
        }
        NumberAnimation { target: slideContent; property: "opacity"; from: 0.0; to: 1.0; duration: 320 }
    }

    Timer {
        interval: 5500
        running: true
        repeat: true
        onTriggered: slideTransition.start()
    }
}
