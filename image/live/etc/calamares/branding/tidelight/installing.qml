import QtQuick
import QtQuick.Layouts

Rectangle {
    color: "#171b24"

    function onActivate() {}
    function onLeave() {}

    ColumnLayout {
        width: parent.width * 0.82
        anchors.centerIn: parent
        spacing: 16

        Image {
            source: "tidelight-os.svg"
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: 96
            Layout.preferredHeight: 96
            sourceSize.width: 192
            sourceSize.height: 192
        }
        Text {
            Layout.fillWidth: true
            text: qsTr("Installing Tidelight OS")
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#f5f7fb"
            font.pointSize: 21
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            text: qsTr("Keep the installation media connected until setup is complete.")
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#c4cdda"
            font.pointSize: 12
        }
    }
}
