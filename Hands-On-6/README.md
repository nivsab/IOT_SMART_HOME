# IoT Hands-On 6 - White Cubes GUI (Assignment 3)

PyQt5 MQTT client for the White Cube broker, with an event handler for the
**Button** cube that raises a **sound alarm**.

## Files

| File | Purpose |
|---|---|
| `CubesGUI.py` | Main GUI app (Connect / Publish / Subscribe / Button Cube - Alarm docks) |
| `cube_simulator.py` | Simulates a Button cube - publishes press events to the broker |
| `mqtt_init.py` | Broker settings: `nb=1` public HiveMQ `broker.hivemq.com:1883` (default, as in Hands-On 3), `nb=0` HIT White Cube (currently unreachable) |
| `MonitorGUI.py`, `GUI_Template/` | Course templates (reference) |

## Requirements

```
pip install PyQt5 paho-mqtt
```

Tested with Python 3.12, paho-mqtt 2.2.0, Windows (sound uses `winsound`).

## Run

```
python CubesGUI.py
python cube_simulator.py              # Enter = press the button, q = quit
python cube_simulator.py --interval 3 # automatic press every 3 seconds
```

The simulator uses the broker from `mqtt_init.py`; override with
`--host/--port/--username/--password/--topic`.

## Features (slide 3 - Steps TODO)

- **Broker IP / port, client name, username & password** - editable in the Connect dock
  (locked while a session is active).
- **Running time** - session length in seconds (`0` = endless); the client
  disconnects automatically when it ends, with a live "Time left" countdown.
- **Topic change** - publish / subscribe topics, QoS and retain, and the Button cube topic.
- **Connection status** - button color (red = disconnected, yellow = connecting,
  green = connected), a status line and the window status bar.
- **Event handler (Button cube)** - subscribes to `iot/NS_0895/ho6/cubes/button`
  (re-subscribes after reconnect). A press is a JSON event
  (`{"cname":"BUTTON","value":1}`) or a plain payload (`1`, `on`, `pressed`).
- **Reaction** - sound alarm (configurable beeps / frequency), red ALARM indicator,
  press counter and a timestamped event log. "Test alarm" triggers it manually.

## Screenshots

Connected to `broker.hivemq.com`, published a message and received 3 Button
presses from the simulator - each one raised the alarm:

![Connected and Button alarm](screenshots/2_connected_button_alarm.png)

| Before connecting | Running time is over |
|---|---|
| ![Disconnected](screenshots/1_disconnected.png) | ![Running time over](screenshots/3_running_time_over.png) |

The full report (Word) is `Hands-On 6 - Assignment 3 Report.docx`.

## Implementation notes

- paho callbacks run on the network thread; `Mqtt_client` is a `QObject` that
  emits Qt signals, so all GUI updates happen on the GUI thread (fixes the
  `Cannot queue arguments of type 'QTextCursor'` warning from the template).
- paho-mqtt 2.x requires `CallbackAPIVersion`; the client uses `VERSION2`.
- Fixed the template bug where the client ID set from the GUI (`clientName`)
  was never used (`clientname`).
- `connect_async` + `loop_start` keep the GUI responsive while connecting.
