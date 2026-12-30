/*
    Layoff OS Plasma splash: shown by ksplashqml between login and the
    desktop. ksplashqml sets `stage` from 1 to 6 as Plasma starts; each stage
    gets its own line and a step of the progress bar. A paper plane crosses
    the sky unless the Lite profile is on.
*/
pragma ComponentBehavior: Bound

import QtQuick
import "Jokes.js" as Jokes

Rectangle {
    id: splash
    color: "#07080d"

    property alias systemFolder: env.systemFolder
    property int stage: 0
    readonly property var lines: Jokes.splashLines(env.humour)
    readonly property string line: lines[Math.max(0, Math.min(lines.length - 1, stage - 1))]

    LayoffEnv {
        id: env
    }

    gradient: Gradient {
        GradientStop { position: 0.0; color: "#07080d" }
        GradientStop { position: 0.62; color: "#151018" }
        GradientStop { position: 1.0; color: "#3a2218" }
    }

    // Sunrise glow on the horizon, growing with each stage.
    Rectangle {
        width: splash.width * 1.2
        height: width
        radius: width / 2
        x: (splash.width - width) / 2
        y: splash.height * (1.02 - 0.06 * Math.min(6, splash.stage))
        color: "#d8955f"
        opacity: 0.16
        Behavior on y {
            enabled: !env.lite
            NumberAnimation { duration: 900; easing.type: Easing.OutCubic }
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: splash.stage >= 1 ? 1 : 0
        Behavior on opacity {
            enabled: !env.lite
            NumberAnimation { duration: 600; easing.type: Easing.InOutQuad }
        }

        Image {
            id: logo
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.36 - height / 2
            source: "file:///usr/share/plymouth/themes/layoffos-splash/logo.png"
            sourceSize.width: 128
            sourceSize.height: 128
            asynchronous: true

            // A small hop at every stage, like the boot splash logo.
            SequentialAnimation {
                id: hop
                NumberAnimation { target: hopShift; property: "y"; to: -14; duration: 160; easing.type: Easing.OutQuad }
                NumberAnimation { target: hopShift; property: "y"; to: 0; duration: 260; easing.type: Easing.OutBounce }
            }
            transform: Translate { id: hopShift }
        }

        Text {
            id: title
            anchors.horizontalCenter: parent.horizontalCenter
            y: logo.y + logo.height + 28
            text: "Layoff OS"
            color: "#f2ede6"
            font.pixelSize: 30
            font.weight: Font.DemiBold
            font.family: "Inter"
        }

        Text {
            id: stageLine
            anchors.horizontalCenter: parent.horizontalCenter
            y: title.y + title.height + 14
            visible: env.ready
            text: env.ready ? (splash.line + (env.humour === "full" ? "…" : "")) : ""
            color: "#e6d2bc"
            font.pixelSize: 16
            font.italic: env.humour === "full"
            font.family: "Inter"
            Accessible.role: Accessible.StaticText
            Accessible.name: text
            Behavior on text {
                enabled: !env.lite
                SequentialAnimation {
                    NumberAnimation { target: stageLine; property: "opacity"; to: 0; duration: 120 }
                    PropertyAction {}
                    NumberAnimation { target: stageLine; property: "opacity"; to: 1; duration: 220 }
                }
            }
        }

        // Six-step progress bar
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: stageLine.y + stageLine.height + 26
            spacing: 6
            Repeater {
                model: 6
                delegate: Rectangle {
                    required property int index
                    width: 34
                    height: 4
                    radius: 2
                    color: index < splash.stage ? "#f2c48d" : "#33f2ede6"
                    Behavior on color {
                        enabled: !env.lite
                        ColorAnimation { duration: 300 }
                    }
                }
            }
        }
    }

    // Paper plane towing a pink slip, once across the sky.
    Item {
        id: plane
        width: 56
        height: 20
        y: splash.height * 0.16
        x: -120
        visible: env.motion

        Rectangle { x: -28; y: 7; width: 20; height: 12; radius: 2; rotation: -6; color: "#f4a7b9"; opacity: 0.85 }
        Canvas {
            anchors.fill: parent
            onPaint: {
                const ctx = getContext("2d");
                ctx.reset();
                ctx.fillStyle = "#f1ece4";
                ctx.beginPath(); ctx.moveTo(0, 10); ctx.lineTo(56, 2); ctx.lineTo(16, 13); ctx.closePath(); ctx.fill();
                ctx.fillStyle = "#c9c1b4";
                ctx.beginPath(); ctx.moveTo(16, 13); ctx.lineTo(56, 2); ctx.lineTo(21, 19); ctx.closePath(); ctx.fill();
            }
        }
        NumberAnimation on x {
            running: env.motion && splash.stage >= 1
            from: -120
            to: splash.width + 60
            duration: 7000
            easing.type: Easing.InOutSine
        }
    }

    onStageChanged: {
        if (!env.lite)
            hop.restart();
    }
}
