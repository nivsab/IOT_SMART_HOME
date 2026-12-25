import sys
import json
import random
import datetime
import threading
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
import paho.mqtt.client as mqtt
from mqtt_init import *

try:
    import winsound
except ImportError:  # not on Windows
    winsound = None

# Creating Client name - should be unique
r = random.randrange(1, 100000)
clientname = "HO6_client-Id-" + str(r)

# Default topics used by this GUI and by cube_simulator.py
button_topic = 'iot/NS_0895/ho6/cubes/button'
gui_pub_topic = 'iot/NS_0895/ho6/gui'
gui_sub_topic = 'iot/NS_0895/ho6/#'


def now():
    return datetime.datetime.now().strftime('%H:%M:%S')


class Mqtt_client(QObject):
    """paho-mqtt wrapper. Callbacks run on paho's network thread, so they
    only emit Qt signals; Qt delivers them to the GUI thread (queued)."""

    connected = pyqtSignal()
    disconnected = pyqtSignal(str)
    message_received = pyqtSignal(str, str)  # topic, payload

    def __init__(self):
        QObject.__init__(self)
        self.client = None
        self.broker = ''
        self.port = 0
        self.clientName = ''
        self.username = ''
        self.password = ''
        self.keepAlive = 60
        self.cleanSession = True
        self.ssl = False

    # Setters and getters
    def get_broker(self):
        return self.broker
    def set_broker(self, value):
        self.broker = value
    def get_port(self):
        return self.port
    def set_port(self, value):
        self.port = value
    def get_clientName(self):
        return self.clientName
    def set_clientName(self, value):
        self.clientName = value
    def get_username(self):
        return self.username
    def set_username(self, value):
        self.username = value
    def get_password(self):
        return self.password
    def set_password(self, value):
        self.password = value
    def get_keepAlive(self):
        return self.keepAlive
    def set_keepAlive(self, value):
        self.keepAlive = value
    def set_cleanSession(self, value):
        self.cleanSession = value
    def set_ssl(self, value):
        self.ssl = value

    def is_connected(self):
        return self.client is not None and self.client.is_connected()

    # paho callbacks (CallbackAPIVersion.VERSION2 signatures)
    def on_log(self, client, userdata, level, buf):
        print("log: " + buf)

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if client is not self.client:  # callback from a stopped session
            return
        if reason_code == 0:
            print("connected OK")
            self.connected.emit()
        else:
            print("Bad connection Returned code=", reason_code)
            self.disconnected.emit("Connection refused: " + str(reason_code))

    def on_connect_fail(self, client, userdata):
        if client is not self.client:  # callback from a stopped session
            return
        print("Connection failed")
        self.disconnected.emit("Connection failed - retrying...")

    def on_disconnect(self, client, userdata, flags, reason_code, properties):
        if client is not self.client:  # callback from a stopped session
            return
        print("DisConnected result code " + str(reason_code))
        self.disconnected.emit("Disconnected (" + str(reason_code) + ")")

    def on_message(self, client, userdata, msg):
        if client is not self.client:  # callback from a stopped session
            return
        topic = msg.topic
        m_decode = str(msg.payload.decode("utf-8", "ignore"))
        print("message from:" + topic, m_decode)
        self.message_received.emit(topic, m_decode)

    def connect_to(self):
        # Init paho mqtt client class (paho-mqtt 2.x needs the callback API version)
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, self.clientName,
                                  clean_session=self.cleanSession)
        self.client.on_connect = self.on_connect
        self.client.on_connect_fail = self.on_connect_fail
        self.client.on_disconnect = self.on_disconnect
        self.client.on_log = self.on_log
        self.client.on_message = self.on_message
        if self.username:
            self.client.username_pw_set(self.username, self.password)
        if self.ssl:
            self.client.tls_set()
        print("Connecting to broker ", self.broker)
        # non-blocking: the network loop performs the actual connect
        self.client.connect_async(self.broker, self.port, self.keepAlive)

    def disconnect_from(self):
        if self.client is not None:
            self.client.disconnect()

    def start_listening(self):
        self.client.loop_start()

    def stop_listening(self):
        if self.client is not None:
            # loop_stop() joins the network thread, which may still be inside a
            # connect attempt - don't block the GUI while it times out
            threading.Thread(target=self.client.loop_stop, daemon=True).start()

    def subscribe_to(self, topic, qos=0):
        self.client.subscribe(topic, qos)

    def unsubscribe_from(self, topic):
        self.client.unsubscribe(topic)

    def publish_to(self, topic, message, qos=0, retain=False):
        self.client.publish(topic, message, qos, retain)


class ConnectionDock(QDockWidget):
    """Connection settings, running time and connection status"""

    def __init__(self, mc, status_bar):
        QDockWidget.__init__(self)

        self.mc = mc
        self.status_bar = status_bar
        self.mc.connected.connect(self.on_connected)
        self.mc.disconnected.connect(self.on_disconnected)
        self.user_disconnect = False

        # stops the session when the running time is over
        self.runTimer = QTimer(self)
        self.runTimer.setSingleShot(True)
        self.runTimer.timeout.connect(self.on_running_time_over)
        # refreshes the "time left" label every second
        self.tickTimer = QTimer(self)
        self.tickTimer.timeout.connect(self.update_time_left)

        self.eHostInput = QLineEdit()
        self.eHostInput.setText(broker_ip)

        self.ePort = QLineEdit()
        self.ePort.setValidator(QIntValidator(1, 65535))
        self.ePort.setMaxLength(5)
        self.ePort.setText(broker_port)

        self.eClientID = QLineEdit()
        self.eClientID.setText(clientname)

        self.eUserName = QLineEdit()
        self.eUserName.setText(username)

        self.ePassword = QLineEdit()
        self.ePassword.setEchoMode(QLineEdit.Password)
        self.ePassword.setText(password)

        self.eKeepAlive = QLineEdit()
        self.eKeepAlive.setValidator(QIntValidator(1, 65535))
        self.eKeepAlive.setText("60")

        self.eRunTime = QSpinBox()
        self.eRunTime.setRange(0, 24 * 3600)
        self.eRunTime.setSuffix(" sec")
        self.eRunTime.setSpecialValueText("endless")
        self.eRunTime.setValue(conn_time)
        self.eRunTime.setToolTip("Session length; 0 stands for endless")

        self.eTimeLeft = QLabel("-")

        self.eSSL = QCheckBox()

        self.eCleanSession = QCheckBox()
        self.eCleanSession.setChecked(True)

        self.eStatus = QLabel()

        self.eConnectbtn = QPushButton("Connect", self)
        self.eConnectbtn.setToolTip("click me to connect")
        self.eConnectbtn.clicked.connect(self.on_button_connect_click)

        formLayot = QFormLayout()
        formLayot.addRow("Host", self.eHostInput)
        formLayot.addRow("Port", self.ePort)
        formLayot.addRow("Client ID", self.eClientID)
        formLayot.addRow("User Name", self.eUserName)
        formLayot.addRow("Password", self.ePassword)
        formLayot.addRow("Keep Alive", self.eKeepAlive)
        formLayot.addRow("Running time", self.eRunTime)
        formLayot.addRow("Time left", self.eTimeLeft)
        formLayot.addRow("SSL", self.eSSL)
        formLayot.addRow("Clean Session", self.eCleanSession)
        formLayot.addRow("Status", self.eStatus)
        formLayot.addRow("", self.eConnectbtn)

        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Connect")

        self.set_status("disconnected")

    def set_status(self, state, text=''):
        colors = {"disconnected": "red", "connecting": "yellow", "connected": "green"}
        self.eConnectbtn.setStyleSheet("background-color: " + colors[state])
        self.eConnectbtn.setText("Disconnect" if state != "disconnected" else "Connect")
        self.eStatus.setText(state if not text else state + " - " + text)
        self.status_bar.showMessage(now() + "  " + (text or state))
        for w in (self.eHostInput, self.ePort, self.eClientID, self.eUserName,
                  self.ePassword, self.eKeepAlive, self.eRunTime, self.eSSL, self.eCleanSession):
            w.setEnabled(state == "disconnected")

    def on_button_connect_click(self):
        if self.mc.client is not None:
            self.stop_session("Disconnected by user")
            return
        if not self.eHostInput.text() or not self.ePort.text():
            self.status_bar.showMessage("Host and Port are required")
            return
        self.mc.set_broker(self.eHostInput.text().strip())
        self.mc.set_port(int(self.ePort.text()))
        self.mc.set_clientName(self.eClientID.text())
        self.mc.set_username(self.eUserName.text())
        self.mc.set_password(self.ePassword.text())
        self.mc.set_keepAlive(int(self.eKeepAlive.text() or 60))
        self.mc.set_cleanSession(self.eCleanSession.isChecked())
        self.mc.set_ssl(self.eSSL.isChecked())
        self.user_disconnect = False
        self.set_status("connecting", self.mc.get_broker() + ":" + str(self.mc.get_port()))
        self.mc.connect_to()
        self.mc.start_listening()

    def on_connected(self):
        self.set_status("connected", self.mc.get_broker() + ":" + str(self.mc.get_port()))
        if self.eRunTime.value() > 0 and not self.runTimer.isActive():
            self.runTimer.start(self.eRunTime.value() * 1000)
            self.tickTimer.start(1000)
            self.update_time_left()

    def on_disconnected(self, reason):
        if self.mc.client is None or self.user_disconnect:
            return
        # paho keeps retrying in the background while the session is active
        self.set_status("connecting", reason)

    def on_running_time_over(self):
        self.stop_session("Running time is over")

    def stop_session(self, reason):
        self.user_disconnect = True
        self.runTimer.stop()
        self.tickTimer.stop()
        self.eTimeLeft.setText("-")
        self.mc.disconnect_from()
        self.mc.stop_listening()
        self.mc.client = None
        self.set_status("disconnected", reason)

    def update_time_left(self):
        self.eTimeLeft.setText(str(self.runTimer.remainingTime() // 1000) + " sec")


class PublishDock(QDockWidget):
    """Publisher"""

    def __init__(self, mc):
        QDockWidget.__init__(self)

        self.mc = mc

        self.ePublisherTopic = QLineEdit()
        self.ePublisherTopic.setText(gui_pub_topic)

        self.eQOS = QComboBox()
        self.eQOS.addItems(["0", "1", "2"])

        self.eRetainCheckbox = QCheckBox()

        self.eMessageBox = QPlainTextEdit()
        self.ePublishButton = QPushButton("Publish", self)

        formLayot = QFormLayout()
        formLayot.addRow("Topic", self.ePublisherTopic)
        formLayot.addRow("QOS", self.eQOS)
        formLayot.addRow("Retain", self.eRetainCheckbox)
        formLayot.addRow("Message", self.eMessageBox)
        formLayot.addRow("", self.ePublishButton)

        self.ePublishButton.clicked.connect(self.on_button_publish_click)

        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Publish")

    def on_button_publish_click(self):
        if not self.mc.is_connected():
            QMessageBox.warning(self, "Publish", "Connect to the broker first")
            return
        self.mc.publish_to(self.ePublisherTopic.text(), self.eMessageBox.toPlainText(),
                           int(self.eQOS.currentText()), self.eRetainCheckbox.isChecked())
        self.ePublishButton.setStyleSheet("background-color: yellow")


class SubscribeDock(QDockWidget):
    """Subscribe"""

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.mc.message_received.connect(self.update_mess_win)

        self.eSubscribeTopic = QLineEdit()
        self.eSubscribeTopic.setText(gui_sub_topic)

        self.eQOS = QComboBox()
        self.eQOS.addItems(["0", "1", "2"])

        self.eRecMess = QTextEdit()
        self.eRecMess.setReadOnly(True)

        self.eSubscribeButton = QPushButton("Subscribe", self)
        self.eSubscribeButton.clicked.connect(self.on_button_subscribe_click)

        self.eClearButton = QPushButton("Clear", self)
        self.eClearButton.clicked.connect(self.eRecMess.clear)

        formLayot = QFormLayout()
        formLayot.addRow("Topic", self.eSubscribeTopic)
        formLayot.addRow("QOS", self.eQOS)
        formLayot.addRow("Received", self.eRecMess)
        formLayot.addRow("", self.eSubscribeButton)
        formLayot.addRow("", self.eClearButton)

        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Subscribe")

    def on_button_subscribe_click(self):
        if not self.mc.is_connected():
            QMessageBox.warning(self, "Subscribe", "Connect to the broker first")
            return
        print(self.eSubscribeTopic.text())
        self.mc.subscribe_to(self.eSubscribeTopic.text(), int(self.eQOS.currentText()))
        self.eSubscribeButton.setStyleSheet("background-color: yellow")

    # update text in received message window (runs in the GUI thread)
    def update_mess_win(self, topic, text):
        self.eRecMess.append("[" + now() + "] " + topic + ": " + text)


class ButtonAlarmDock(QDockWidget):
    """Event handler for the Button cube: a press triggers a sound alarm"""

    PRESS_VALUES = ('1', 'on', 'true', 'press', 'pressed', 'click', 'clicked')

    def __init__(self, mc):
        QDockWidget.__init__(self)
        self.mc = mc
        self.mc.connected.connect(self.on_connected)
        self.mc.message_received.connect(self.on_message)
        self.subscribed_topic = ''
        self.press_count = 0

        self.eButtonTopic = QLineEdit()
        self.eButtonTopic.setText(button_topic)

        self.eApplyButton = QPushButton("Listen", self)
        self.eApplyButton.setToolTip("subscribe to the Button cube topic")
        self.eApplyButton.clicked.connect(self.subscribe_button_topic)

        self.eAlarmEnabled = QCheckBox("enabled")
        self.eAlarmEnabled.setChecked(True)

        self.eBeeps = QSpinBox()
        self.eBeeps.setRange(1, 10)
        self.eBeeps.setValue(3)

        self.eFreq = QSpinBox()
        self.eFreq.setRange(200, 4000)
        self.eFreq.setSingleStep(100)
        self.eFreq.setValue(1000)
        self.eFreq.setSuffix(" Hz")

        self.eLed = QLabel("idle")
        self.eLed.setAlignment(Qt.AlignCenter)
        self.eLed.setMinimumHeight(30)

        self.eCount = QLabel("0")

        self.eTestButton = QPushButton("Test alarm", self)
        self.eTestButton.clicked.connect(lambda: self.raise_alarm("test"))

        self.eEventLog = QTextEdit()
        self.eEventLog.setReadOnly(True)

        # returns the indicator to idle after an alarm
        self.ledTimer = QTimer(self)
        self.ledTimer.setSingleShot(True)
        self.ledTimer.timeout.connect(lambda: self.set_led(False))

        formLayot = QFormLayout()
        formLayot.addRow("Button topic", self.eButtonTopic)
        formLayot.addRow("", self.eApplyButton)
        formLayot.addRow("Sound alarm", self.eAlarmEnabled)
        formLayot.addRow("Beeps", self.eBeeps)
        formLayot.addRow("Frequency", self.eFreq)
        formLayot.addRow("Indicator", self.eLed)
        formLayot.addRow("Presses", self.eCount)
        formLayot.addRow("", self.eTestButton)
        formLayot.addRow("Events", self.eEventLog)

        widget = QWidget(self)
        widget.setLayout(formLayot)
        self.setWidget(widget)
        self.setWindowTitle("Button Cube - Alarm")

        self.set_led(False)

    def on_connected(self):
        # (re)subscribe on every connect - also after an automatic reconnect
        self.subscribed_topic = ''
        self.subscribe_button_topic()

    def subscribe_button_topic(self):
        if not self.mc.is_connected():
            return
        topic = self.eButtonTopic.text().strip()
        if self.subscribed_topic and self.subscribed_topic != topic:
            self.mc.unsubscribe_from(self.subscribed_topic)
        self.mc.subscribe_to(topic)
        self.subscribed_topic = topic
        self.log("listening on " + topic)

    def on_message(self, topic, payload):
        if not self.subscribed_topic or not mqtt.topic_matches_sub(self.subscribed_topic, topic):
            return
        if self.is_button_press(payload):
            self.press_count += 1
            self.eCount.setText(str(self.press_count))
            self.raise_alarm(topic)
        else:
            self.log("ignored: " + payload)

    def is_button_press(self, payload):
        """Accepts a JSON event such as {"cname":"BUTTON","value":1}
        or a plain payload such as 1 / pressed."""
        try:
            data = json.loads(payload)
        except ValueError:
            data = payload
        if isinstance(data, dict):
            for key in ('value', 'state', 'pressed', 'event'):
                if key in data:
                    data = data[key]
                    break
            else:
                return False
        return str(data).strip().lower() in self.PRESS_VALUES

    def raise_alarm(self, source):
        self.log("Test alarm" if source == "test" else "BUTTON PRESSED -> alarm")
        self.set_led(True)
        self.ledTimer.start(2000)
        if self.eAlarmEnabled.isChecked():
            # beep in a worker thread so the GUI stays responsive
            threading.Thread(target=self.play_sound,
                             args=(self.eBeeps.value(), self.eFreq.value()),
                             daemon=True).start()

    @staticmethod
    def play_sound(beeps, freq):
        for _ in range(beeps):
            if winsound:
                winsound.Beep(freq, 250)
            else:
                print('\a', end='', flush=True)

    def set_led(self, alarm):
        if alarm:
            self.eLed.setText("ALARM!")
            self.eLed.setStyleSheet("background-color: red; color: white; font-weight: bold")
        else:
            self.eLed.setText("idle")
            self.eLed.setStyleSheet("background-color: lightgray")

    def log(self, text):
        self.eEventLog.append("[" + now() + "] " + text)


class MainWindow(QMainWindow):

    def __init__(self, parent=None):
        QMainWindow.__init__(self, parent)

        # Init of Mqtt_client class
        self.mc = Mqtt_client()

        # set up main window
        self.setGeometry(30, 100, 1000, 700)
        self.setWindowTitle('White Cubes GUI - Button Alarm')
        self.statusBar()

        # Init QDockWidget objects
        self.connectionDock = ConnectionDock(self.mc, self.statusBar())
        self.publishDock = PublishDock(self.mc)
        self.subscribeDock = SubscribeDock(self.mc)
        self.buttonAlarmDock = ButtonAlarmDock(self.mc)

        self.addDockWidget(Qt.LeftDockWidgetArea, self.connectionDock)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.buttonAlarmDock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.publishDock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.subscribeDock)

    def closeEvent(self, event):
        if self.mc.client is not None:
            self.connectionDock.stop_session("closing")
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    mainwin = MainWindow()
    mainwin.show()
    sys.exit(app.exec_())
