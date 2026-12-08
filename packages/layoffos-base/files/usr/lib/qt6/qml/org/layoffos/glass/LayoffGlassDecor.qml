/*
    Layoff OS — Shared Golden Gate Liquid Glass & Funny UI layer for Lockscreen & SDDM.
*/
pragma ComponentBehavior: Bound

import QtQuick

Item {
    id: decor

    property string badgeText: "LAYOFF OS · OUT OF OFFICE"
    property string idleHintText: "Move mouse or press any key · 0 meetings today"
    property bool uiVisible: true
    property real authCenterY: height * 0.5
    property real clockBottomY: height * 0.25
    property bool clockVisible: true
    property int quipIndex: 0
    property int failIndex: 0

    readonly property var quips: [
        "Severance package includes unlimited Arch updates.",
        "0 Slack pings waiting. Probably.",
        "Gone to touch grass. Kernel holding the fort.",
        "HR called. Just kidding — enter password to unlock.",
        "Golden Gate Dark: brighter future, darker glass.",
        "Your GPU is silently judging your open Chrome tabs.",
        "No standup at 9 AM. Sleep well, systemd.",
        "Productivity mode: admiring Liquid Glass in silence.",
        "System secured with Liquid Glass and mild sarcasm."
    ]

    readonly property var failMessages: [
        "Nope! Even HR knows that's not your password.",
        "401 Unauthorized: Coffee level critically low.",
        "Nice try, recruiter. Check your typing.",
        "Access denied. Did Caps Lock stage a coup?",
        "Still wrong. Take a breath and blame Monday."
    ]

    function nextFailMessage(): string {
        const msg = failMessages[failIndex % failMessages.length];
        failIndex = (failIndex + 1) % failMessages.length;
        return msg;
    }

    function nextQuip(): void {
        quipIndex = (quipIndex + 1) % quips.length;
    }

    Component.onCompleted: {
        quipIndex = Math.floor(Math.random() * quips.length);
        failIndex = Math.floor(Math.random() * failMessages.length);
    }

    Timer {
        interval: 9000
        running: decor.visible && decor.uiVisible
        repeat: true
        onTriggered: decor.nextQuip()
    }

    // Subtle dark gradient scrim so Liquid Glass contrast stays crisp
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#7807080d" }
            GradientStop { position: 0.45; color: "#4408090f" }
            GradientStop { position: 1.0; color: "#8806070b" }
        }
    }

    // Twinkling Golden Gate night-sky stars
    Repeater {
        model: [
            { x: 0.12, y: 0.10, s: 2, d: 3400 },
            { x: 0.23, y: 0.18, s: 3, d: 4800 },
            { x: 0.34, y: 0.07, s: 2, d: 4100 },
            { x: 0.46, y: 0.14, s: 2, d: 5300 },
            { x: 0.59, y: 0.09, s: 3, d: 3900 },
            { x: 0.71, y: 0.16, s: 2, d: 4500 },
            { x: 0.84, y: 0.11, s: 3, d: 3600 },
            { x: 0.91, y: 0.22, s: 2, d: 5100 },
            { x: 0.17, y: 0.30, s: 2, d: 4300 },
            { x: 0.78, y: 0.28, s: 2, d: 3700 }
        ]

        delegate: Rectangle {
            id: star
            required property var modelData
            x: decor.width * star.modelData.x
            y: decor.height * star.modelData.y
            width: star.modelData.s
            height: star.modelData.s
            radius: width * 0.5
            color: (star.modelData.s > 2) ? "#f2c48d" : "#eef1f8"
            opacity: 0.25

            SequentialAnimation on opacity {
                loops: Animation.Infinite
                // Stop with the rest of the UI when the locked screen goes idle.
                running: decor.visible && decor.uiVisible
                NumberAnimation { to: 0.85; duration: star.modelData.d * 0.45; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.18; duration: star.modelData.d * 0.55; easing.type: Easing.InOutSine }
            }
        }
    }

    // Gentle breathing Golden Gate copper ambient glow behind the auth card
    Rectangle {
        id: copperHalo
        width: 560
        height: 560
        radius: width * 0.5
        x: Math.round((decor.width - width) * 0.5)
        y: Math.round(decor.authCenterY - height * 0.5)
        opacity: decor.uiVisible ? 0.22 : 0.08
        color: "#d8955f"

        Behavior on opacity {
            NumberAnimation { duration: 450; easing.type: Easing.InOutQuad }
        }

        SequentialAnimation on scale {
            loops: Animation.Infinite
            running: decor.visible && decor.uiVisible
            NumberAnimation { from: 0.96; to: 1.05; duration: 4200; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.05; to: 0.96; duration: 4200; easing.type: Easing.InOutSine }
        }

        Rectangle {
            anchors.centerIn: parent
            width: parent.width * 0.74
            height: parent.height * 0.74
            radius: width * 0.5
            color: "#090a10"
            opacity: 0.88
        }
    }

    // Idle pill below clock when UI is faded out
    Rectangle {
        id: idlePill
        visible: decor.clockVisible && !decor.uiVisible && opacity > 0.01
        opacity: (!decor.uiVisible && decor.clockVisible) ? 0.9 : 0.0
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.min(decor.height - 96, decor.clockBottomY + 14)
        width: idleLabel.implicitWidth + 32
        height: 32
        radius: 16
        color: "#880b0d14"
        border.width: 1
        border.color: "#38f2c48d"

        Behavior on opacity {
            NumberAnimation { duration: 350; easing.type: Easing.InOutQuad }
        }

        Text {
            id: idleLabel
            anchors.centerIn: parent
            text: decor.idleHintText
            color: "#e6d2bc"
            font.pixelSize: 13
            font.weight: Font.Medium
        }
    }

    // Floating Golden Gate Pure Liquid Glass card framing user avatar + password + actions
    Rectangle {
        id: glassCard
        width: Math.min(decor.width - 40, 460)
        height: Math.min(decor.height - 84, 464)
        x: Math.round((decor.width - width) * 0.5)
        y: Math.max(20, Math.min(decor.height - height - 58, Math.round(decor.authCenterY - height * 0.50)))
        radius: 28
        opacity: decor.uiVisible ? 1.0 : 0.0
        visible: opacity > 0.01
        scale: decor.uiVisible ? 1.0 : 0.96

        Behavior on opacity {
            NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
        }

        gradient: Gradient {
            GradientStop { position: 0.0; color: "#cc12141e" }
            GradientStop { position: 0.55; color: "#c40c0d14" }
            GradientStop { position: 1.0; color: "#d608090e" }
        }
        border.width: 1
        border.color: "#44f2c48d"

        // Top specular glass highlight edge
        Rectangle {
            anchors {
                top: parent.top
                left: parent.left
                right: parent.right
                topMargin: 1
                leftMargin: 28
                rightMargin: 28
            }
            height: 1
            color: "#40ffffff"
        }

        // Top status pill inside the card
        Rectangle {
            id: statusChip
            anchors {
                top: parent.top
                topMargin: 16
                horizontalCenter: parent.horizontalCenter
            }
            width: chipRow.implicitWidth + 24
            height: 26
            radius: 13
            color: "#5519161b"
            border.width: 1
            border.color: "#3cf2c48d"

            Row {
                id: chipRow
                anchors.centerIn: parent
                spacing: 8

                Rectangle {
                    width: 7
                    height: 7
                    radius: 3.5
                    anchors.verticalCenter: parent.verticalCenter
                    color: "#5fd38d"

                    SequentialAnimation on opacity {
                        loops: Animation.Infinite
                        running: decor.visible && decor.uiVisible
                        NumberAnimation { to: 0.45; duration: 1400; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1.0; duration: 1400; easing.type: Easing.InOutSine }
                    }
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: decor.badgeText
                    color: "#f2c48d"
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.1
                }
            }
        }

        // Bottom funny quip inside the glass card (click to cycle!)
        Item {
            anchors {
                left: parent.left
                right: parent.right
                bottom: parent.bottom
                leftMargin: 22
                rightMargin: 22
                bottomMargin: 14
            }
            height: quipText.implicitHeight

            Text {
                id: quipText
                anchors.fill: parent
                text: decor.quips[decor.quipIndex]
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                color: "#b4b4c2"
                font.pixelSize: 13
                font.italic: true
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: decor.nextQuip()
            }
        }
    }
}
