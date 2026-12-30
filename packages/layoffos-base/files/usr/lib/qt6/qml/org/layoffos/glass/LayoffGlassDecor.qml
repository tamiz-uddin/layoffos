/*
    Layoff OS — shared Golden Gate Liquid Glass layer for the lock screen and
    the SDDM login screen: night sky, glass card, rotating one-liners and a few
    easter eggs. It sits behind Plasma's own password field and buttons and
    never handles a password itself.

    Jokes come from Jokes.js; LayoffEnv says how much humour the system wants
    and whether the Lite profile is on (then nothing decorative moves).
*/
pragma ComponentBehavior: Bound

import QtQuick
import "Jokes.js" as Jokes

Item {
    id: decor

    // "lock" or "login".
    property alias systemFolder: settings.systemFolder
    property string where: "lock"
    property string badgeText: Jokes.badge(settings.humour, where, seed)
    property string idleHintText: Jokes.idleHint(settings.humour, where)
    // Login screen: the selected user's display name, for the greeting.
    property string greetingName: ""
    property bool uiVisible: true
    property real authCenterY: height * 0.5
    property real clockBottomY: height * 0.25
    property bool clockVisible: true

    property int seed: Math.floor(Math.random() * 1000)
    property int quipIndex: seed
    property var quipPool: []
    property int failCount: 0
    property string toast: ""
    property int badgeClicks: 0

    readonly property bool fun: settings.ready && settings.humour !== "off"
    readonly property bool animate: !settings.lite

    LayoffEnv {
        id: settings
        readUserState: decor.where === "lock"
        onReadyChanged: {
            decor.refreshQuips();
            decor.greet();
        }
        onHumourChanged: decor.refreshQuips()
    }

    function refreshQuips(): void {
        quipPool = Jokes.quips(settings.humour, new Date(), settings.daysSinceInstall);
        if (quipPool.length > 0)
            quipIndex = quipIndex % quipPool.length;
    }

    function nextQuip(): void {
        refreshQuips();
        if (quipPool.length > 0)
            quipIndex = (quipIndex + 1) % quipPool.length;
    }

    readonly property string currentLine: {
        if (!fun)
            return "";
        if (toast !== "")
            return toast;
        return quipPool.length > 0 ? quipPool[quipIndex % quipPool.length] : "";
    }

    // Called by the lock/login screen when auth fails; returns the text to show.
    function failMessage(stock: string): string {
        failCount++;
        if (where === "lock" && settings.humour === "full" && animate)
            shake.restart();
        return Jokes.failMessage(settings.humour, failCount, stock);
    }

    function capsLockMessage(stock: string): string {
        return Jokes.capsLock(settings.humour, stock);
    }

    function showToast(text: string): void {
        toast = text;
        toastTimer.restart();
    }

    // Login screen: greet the selected user once the settings are known.
    function greet(): void {
        if (where !== "login" || !settings.ready)
            return;
        const hello = Jokes.greeting(settings.humour, greetingName, settings.daysSinceInstall, new Date());
        if (hello !== "")
            showToast(hello);
    }

    Component.onCompleted: refreshQuips()
    onGreetingNameChanged: greet()

    Timer {
        id: toastTimer
        interval: 6000
        onTriggered: decor.toast = ""
    }

    Timer {
        interval: 9000
        running: decor.visible && decor.uiVisible && decor.fun
        repeat: true
        onTriggered: if (decor.toast === "") decor.nextQuip()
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
            opacity: 0.4

            SequentialAnimation on opacity {
                loops: Animation.Infinite
                // Stop with the rest of the UI when the locked screen goes idle, and in Lite.
                running: decor.visible && decor.uiVisible && decor.animate
                NumberAnimation { to: 0.85; duration: star.modelData.d * 0.45; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.18; duration: star.modelData.d * 0.55; easing.type: Easing.InOutSine }
            }
        }
    }

    // Idle easter egg: a paper plane towing a pink slip crosses the sky now and
    // then while the screen sits locked. Full humour only, never in Lite, and
    // it gives up after ten minutes (the display is off by then anyway).
    Item {
        id: plane
        width: 64
        height: 22
        visible: false
        z: 1

        property int flights: 0

        Rectangle {
            id: slip
            x: -30
            y: 8
            width: 22
            height: 13
            radius: 2
            rotation: -6
            color: "#f4a7b9"
            opacity: 0.85
            Rectangle { x: 4; y: 4; width: 14; height: 1; color: "#b86a7c" }
            Rectangle { x: 4; y: 7; width: 10; height: 1; color: "#b86a7c" }
        }
        Rectangle { x: -8; y: 13; width: 9; height: 1; color: "#80f4a7b9" }

        Canvas {
            id: planeShape
            anchors.fill: parent
            onPaint: {
                const ctx = getContext("2d");
                ctx.reset();
                ctx.fillStyle = "#f1ece4";
                ctx.beginPath();
                ctx.moveTo(0, 11); ctx.lineTo(64, 2); ctx.lineTo(18, 14); ctx.closePath();
                ctx.fill();
                ctx.fillStyle = "#c9c1b4";
                ctx.beginPath();
                ctx.moveTo(18, 14); ctx.lineTo(64, 2); ctx.lineTo(24, 21); ctx.closePath();
                ctx.fill();
            }
        }

        SequentialAnimation {
            id: flight
            ScriptAction {
                script: {
                    plane.y = decor.height * (0.08 + Math.random() * 0.14);
                    plane.visible = true;
                }
            }
            ParallelAnimation {
                NumberAnimation { target: plane; property: "x"; from: -90; to: decor.width + 40; duration: 9000; easing.type: Easing.InOutSine }
                SequentialAnimation {
                    NumberAnimation { target: plane; property: "rotation"; from: -4; to: 3; duration: 4500; easing.type: Easing.InOutSine }
                    NumberAnimation { target: plane; property: "rotation"; from: 3; to: -4; duration: 4500; easing.type: Easing.InOutSine }
                }
            }
            ScriptAction { script: plane.visible = false }
        }

        Timer {
            id: flightTimer
            interval: plane.flights === 0 ? 20000 : 45000
            repeat: true
            running: decor.where === "lock" && !decor.uiVisible && settings.motion && plane.flights < 12
            onTriggered: {
                plane.flights++;
                flight.restart();
            }
        }

        Connections {
            target: decor
            function onUiVisibleChanged() {
                if (decor.uiVisible) {
                    flight.stop();
                    plane.visible = false;
                    plane.flights = 0;
                }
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
            running: decor.visible && decor.uiVisible && decor.animate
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
        width: Math.max(0, Math.min(decor.width - 40, 460))
        height: Math.max(0, Math.min(decor.height - 84, 464))
        x: Math.round((decor.width - width) * 0.5)
        y: Math.max(20, Math.min(decor.height - height - 58, Math.round(decor.authCenterY - height * 0.50)))
        radius: 28
        opacity: decor.uiVisible ? 1.0 : 0.0
        visible: opacity > 0.01
        scale: decor.uiVisible ? 1.0 : 0.96
        transform: Translate { id: shakeShift }

        Behavior on opacity {
            NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
        }

        // Wrong password: the card shakes its head.
        SequentialAnimation {
            id: shake
            NumberAnimation { target: shakeShift; property: "x"; to: -12; duration: 50 }
            NumberAnimation { target: shakeShift; property: "x"; to: 10; duration: 70 }
            NumberAnimation { target: shakeShift; property: "x"; to: -7; duration: 70 }
            NumberAnimation { target: shakeShift; property: "x"; to: 4; duration: 60 }
            NumberAnimation { target: shakeShift; property: "x"; to: 0; duration: 50 }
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

        // Top status pill inside the card. Five clicks: confetti.
        Rectangle {
            id: statusChip
            anchors {
                top: parent.top
                topMargin: 16
                horizontalCenter: parent.horizontalCenter
            }
            visible: decor.fun && decor.badgeText !== ""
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
                        running: decor.visible && decor.uiVisible && decor.animate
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

            MouseArea {
                anchors.fill: parent
                enabled: settings.humour === "full"
                onClicked: {
                    decor.badgeClicks++;
                    badgeClickReset.restart();
                    if (decor.badgeClicks >= 5) {
                        decor.badgeClicks = 0;
                        decor.showToast(Jokes.confettiLine());
                        if (decor.animate)
                            confetti.burst();
                    }
                }
            }
            Timer {
                id: badgeClickReset
                interval: 2500
                onTriggered: decor.badgeClicks = 0
            }
        }

        // Bottom one-liner inside the glass card (click to cycle)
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
            visible: decor.currentLine !== ""

            Text {
                id: quipText
                anchors.fill: parent
                text: decor.currentLine
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                color: decor.toast !== "" ? "#f2c48d" : "#b4b4c2"
                font.pixelSize: 13
                font.italic: true
                Accessible.role: Accessible.StaticText
                Accessible.name: text
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    decor.toast = "";
                    decor.nextQuip();
                }
            }
        }
    }

    // Confetti for the badge easter egg: 48 pieces, created lazily on burst.
    Item {
        id: confetti
        anchors.fill: parent
        z: 2
        visible: false
        readonly property var colours: ["#f2c48d", "#f4a7b9", "#5fd38d", "#8fb8ff", "#eef1f8", "#d8955f"]

        function burst(): void {
            if (visible) {
                for (let i = 0; i < pieces.count; i++)
                    pieces.itemAt(i).fall(); // qmllint disable missing-property
            } else {
                visible = true;
            }
            hideTimer.restart();
        }

        Timer {
            id: hideTimer
            interval: 3600
            onTriggered: confetti.visible = false
        }

        Repeater {
            id: pieces
            model: confetti.visible ? 48 : 0
            delegate: Rectangle {
                id: piece
                required property int index
                width: 6 + (index % 3) * 2
                height: 10 - (index % 3) * 2
                radius: 1
                color: confetti.colours[index % confetti.colours.length]
                x: decor.width * 0.5
                y: glassCard.y + 30

                Component.onCompleted: fall()

                function fall(): void {
                    const dx = (Math.random() - 0.5) * decor.width * 0.9;
                    fallX.from = decor.width * 0.5 + (Math.random() - 0.5) * 60;
                    fallX.to = fallX.from + dx;
                    fallY.from = glassCard.y + 30;
                    fallY.to = decor.height + 20;
                    spin.from = Math.random() * 360;
                    spin.to = spin.from + 360 + Math.random() * 540;
                    fallAnim.restart();
                }

                ParallelAnimation {
                    id: fallAnim
                    NumberAnimation { id: fallX; target: piece; property: "x"; duration: 3200; easing.type: Easing.OutQuad }
                    NumberAnimation { id: fallY; target: piece; property: "y"; duration: 3200; easing.type: Easing.InQuad }
                    NumberAnimation { id: spin; target: piece; property: "rotation"; duration: 3200 }
                }
            }
        }
    }
}
