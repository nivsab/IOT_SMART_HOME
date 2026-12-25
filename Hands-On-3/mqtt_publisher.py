import argparse
import os
import time
import paho.mqtt.client as mqtt

from config import (BROKER, PORT, KEEPALIVE, PUB_CLIENT_ID, SUBTOPICS,
                    WILL_TOPIC, WILL_MESSAGE, TESTS)


def on_log(client, userdata, level, buf):
    print("log: " + buf)
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("connected OK")
    else:
        print("Bad connection Returned code=", rc)
def on_disconnect(client, userdata, flags, rc, properties=None):
    print("DisConnected result code " + str(rc))

parser = argparse.ArgumentParser(description="MQTT publisher")
parser.add_argument("--test", type=int, choices=TESTS, help="test number 1-5 from the presentation")
parser.add_argument("--clean", choices=["true", "false"], help="clean_session flag (overrides --test)")
parser.add_argument("--qos", type=int, choices=[0, 1, 2], help="publish QoS (overrides --test)")
parser.add_argument("--retain", action="store_true", help="publish with the retain flag")
parser.add_argument("--count", type=int, default=3, help="messages per subtopic")
parser.add_argument("--crash", action="store_true",
                    help="exit without DISCONNECT so the broker sends the Last Will")
parser.add_argument("--clear-retained", action="store_true",
                    help="delete the retained messages on the subtopics and exit")
args = parser.parse_args()

settings = dict(TESTS.get(args.test, dict(clean_session=True, pub_qos=0)))
if args.clean:
    settings["clean_session"] = args.clean == "true"
if args.qos is not None:
    settings["pub_qos"] = args.qos
clean_session = settings["clean_session"]
pub_qos = settings["pub_qos"]

print(f"Test={args.test} clean_session={clean_session} pub_qos={pub_qos} "
      f"retain={args.retain} keepalive={KEEPALIVE}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, PUB_CLIENT_ID,
                     clean_session=clean_session)  # create new client instance
client.on_connect = on_connect  # bind call back function
client.on_disconnect = on_disconnect
client.on_log = on_log

# Last Will must be set before connect()
client.will_set(WILL_TOPIC, WILL_MESSAGE, qos=1, retain=False)

print("Connecting to broker ", BROKER)
client.connect(BROKER, PORT, keepalive=KEEPALIVE)  # connect to broker
client.loop_start()
# wait for CONNACK before publishing
for _ in range(100):
    if client.is_connected():
        break
    time.sleep(0.1)

if args.clear_retained:
    # An empty retained payload removes the retained message from the broker
    for topic in SUBTOPICS:
        client.publish(topic, "", qos=1, retain=True).wait_for_publish()
        print("Cleared retained message on: " + topic)
else:
    kind = "retained" if args.retain else "none retained"
    for topic in SUBTOPICS:
        for i in range(args.count):
            label = f"test {args.test}" if args.test else "demo"
            msg = f"{label} '{kind}' message {i}"
            client.publish(topic, msg, qos=pub_qos, retain=args.retain).wait_for_publish()
            print(f"Sent: '{msg}' to: '{topic}'")
            time.sleep(0.5)

if args.crash:
    print("Simulating crash - exiting without DISCONNECT (Last Will should be sent)")
    os._exit(1)

time.sleep(1)
client.disconnect()  # disconnect
client.loop_stop()
print("End publish_client run script")
