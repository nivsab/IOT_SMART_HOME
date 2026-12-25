import argparse
import time
import paho.mqtt.client as mqtt
from config import BROKER, PORT, KEEPALIVE, SUB_CLIENT_ID, SUBTOPICS, WILL_TOPIC, TESTS

def on_log(client, userdata, level, buf):
    print("log: " + buf)
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("connected OK, session present:", flags.session_present)
        for topic in SUBTOPICS + [WILL_TOPIC]:
            client.subscribe(topic, qos=userdata["sub_qos"])
    else:
        print("Bad connection Returned code=", rc)
def on_disconnect(client, userdata, flags, rc, properties=None):
    print("DisConnected result code " + str(rc))
def on_message(client, userdata, msg):
    m_decode = str(msg.payload.decode("utf-8", "ignore"))
    if not msg.payload:
        m_decode = "(empty payload - sent by --clear-retained)"
    print(f"Message Topic: {msg.topic}  qos={msg.qos} retain={bool(msg.retain)}")
    print("message received: ", m_decode)


parser = argparse.ArgumentParser(description="MQTT subscriber")
parser.add_argument("--test", type=int, choices=TESTS, help="test number 1-5 from the presentation")
parser.add_argument("--clean", choices=["true", "false"], help="clean_session flag (overrides --test)")
parser.add_argument("--qos", type=int, choices=[0, 1, 2], help="subscribe QoS (overrides --test)")
parser.add_argument("--duration", type=int, default=10, help="seconds to stay connected")
args = parser.parse_args()

settings = dict(TESTS.get(args.test, dict(clean_session=True, sub_qos=0)))
if args.clean:
    settings["clean_session"] = args.clean == "true"
if args.qos is not None:
    settings["sub_qos"] = args.qos
clean_session = settings["clean_session"]
sub_qos = settings["sub_qos"]

print(f"Test={args.test} clean_session={clean_session} sub_qos={sub_qos} keepalive={KEEPALIVE}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, SUB_CLIENT_ID,
                     clean_session=clean_session,
                     userdata={"sub_qos": sub_qos})  # create new client instance
client.on_connect = on_connect  # bind call back function
client.on_disconnect = on_disconnect
client.on_log = on_log
client.on_message = on_message

print("Connecting to broker ", BROKER)
client.connect(BROKER, PORT, keepalive=KEEPALIVE)  # connect to broker

client.loop_start()  # Start loop
time.sleep(args.duration)
client.disconnect()  # disconnect
client.loop_stop()  # Stop loop
