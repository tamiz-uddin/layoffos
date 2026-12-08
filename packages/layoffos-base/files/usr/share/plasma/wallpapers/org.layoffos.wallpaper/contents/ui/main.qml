pragma ComponentBehavior: Bound
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root

    readonly property var cfg: root.configuration
    // Off unless switched on: while anything here animates, the whole desktop
    // (and every glass surface above it) is redrawn every frame.
    readonly property bool animOn: cfg["EnableAnimations"] === true
    readonly property bool planeOn: cfg["ShowPaperPlane"] !== false

    Component.onCompleted: {
        root.loading = false
    }

    Rectangle {
        anchors.fill: parent
        color: "#090b10"
    }

    Image {
        id: backdrop
        anchors.fill: parent
        source: root.cfg["Image"] || "file:///usr/share/wallpapers/MacGoldenGate/contents/images_dark/4480x3088.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
        // Decode at screen resolution, not the file's 4480x3088 (~55 MB of
        // texture). With PreserveAspectCrop Qt picks the size that covers.
        sourceSize.width: root.width > 0 ? Math.ceil(root.width * Screen.devicePixelRatio) : 0
        sourceSize.height: root.height > 0 ? Math.ceil(root.height * Screen.devicePixelRatio) : 0
    }

    // Subtle breathing warm copper Liquid Glass glow
    Rectangle {
        id: copperAura
        width: parent.width * 0.72
        height: parent.height * 0.55
        x: parent.width * 0.28
        y: parent.height * 0.12
        radius: width * 0.5
        opacity: root.animOn ? 0.14 : 0.0
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#55d8955f" }
            GradientStop { position: 0.55; color: "#22f2c48d" }
            GradientStop { position: 1.0; color: "transparent" }
        }

        SequentialAnimation on opacity {
            running: root.animOn
            loops: Animation.Infinite
            NumberAnimation { from: 0.08; to: 0.22; duration: 6500; easing.type: Easing.InOutSine }
            NumberAnimation { from: 0.22; to: 0.08; duration: 6500; easing.type: Easing.InOutSine }
        }
    }

    // Softly twinkling upper-sky motes
    Repeater {
        model: root.animOn ? 18 : 0
        delegate: Rectangle {
            id: mote
            required property int index
            readonly property real baseX: ((mote.index * 197 + 43) % 1000) / 1000.0
            readonly property real baseY: ((mote.index * 131 + 19) % 520) / 1000.0
            readonly property int sz: (mote.index % 3 === 0) ? 3 : 2
            x: parent.width * baseX
            y: parent.height * baseY
            width: sz
            height: sz
            radius: sz / 2
            color: (mote.index % 4 === 0) ? "#f2c48d" : "#e8ecf5"
            opacity: 0.18

            SequentialAnimation on opacity {
                running: root.animOn
                loops: Animation.Infinite
                PauseAnimation { duration: (mote.index % 6) * 450 }
                NumberAnimation { from: 0.10; to: 0.65; duration: 2200 + (mote.index % 5) * 400; easing.type: Easing.InOutSine }
                NumberAnimation { from: 0.65; to: 0.10; duration: 2200 + (mote.index % 5) * 400; easing.type: Easing.InOutSine }
            }
        }
    }

    // Periodic gliding pink-slip paper aeroplane
    Canvas {
        id: paperPlane
        visible: root.animOn && root.planeOn
        width: 34
        height: 22
        y: parent.height * 0.16
        x: -60
        opacity: 0.78

        onPaint: {
            const ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.fillStyle = "rgba(242, 196, 141, 0.92)"
            ctx.beginPath()
            ctx.moveTo(2, 12)
            ctx.lineTo(32, 8)
            ctx.lineTo(10, 19)
            ctx.closePath()
            ctx.fill()
            ctx.fillStyle = "rgba(216, 149, 95, 0.78)"
            ctx.beginPath()
            ctx.moveTo(10, 19)
            ctx.lineTo(32, 8)
            ctx.lineTo(14, 13)
            ctx.closePath()
            ctx.fill()
        }

        SequentialAnimation {
            running: root.animOn && root.planeOn
            loops: Animation.Infinite
            PauseAnimation { duration: 12000 }
            ParallelAnimation {
                NumberAnimation {
                    target: paperPlane
                    property: "x"
                    from: -60
                    to: root.width + 80
                    duration: 9500
                    easing.type: Easing.InOutSine
                }
                SequentialAnimation {
                    NumberAnimation {
                        target: paperPlane
                        property: "y"
                        from: root.height * 0.22
                        to: root.height * 0.12
                        duration: 4750
                        easing.type: Easing.InOutSine
                    }
                    NumberAnimation {
                        target: paperPlane
                        property: "y"
                        from: root.height * 0.12
                        to: root.height * 0.19
                        duration: 4750
                        easing.type: Easing.InOutSine
                    }
                }
            }
            PropertyAction { target: paperPlane; property: "x"; value: -60 }
        }
    }
}
