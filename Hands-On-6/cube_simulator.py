"""Button cube simulator - publishes button press events like a White Cube.

Usage:
    python cube_simulator.py                 # press Enter to "press" the button, q to quit
    python cube_simulator.py --interval 5    # press automatically every 5 seconds
"""
import sys
import json
import time
import random
import argparse
import paho.mqtt.client as mqtt
from mqtt_init import *

DEFAULT_TOPIC = 'iot/NS_0895/ho6/cubes/button'


def press_message():
    return json.dumps({"type": "event", "cname": "BUTTON", "addr": 0, "value": 1})


def main():
    parser = argparse.ArgumentParser(description="White Cube Button simulator")
    parser.add_argument('--host', default=broker_ip)
    parser.add_argument('--port', type=int, default=int(broker_port))
    parser.add_argument('--username', default=username)
    parser.add_argument('--password', default=password)
    parser.add_argument('--topic', default=DEFAULT_TOPIC)
    parser.add_argument('--interval', type=float, default=0,
                        help="seconds between automatic presses (0 = manual)")
    parser.add_argument('--count', type=int, default=0,
                        help="number of automatic presses (0 = endless)")
    args = parser.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         "HO6_button_sim-" + str(random.randrange(1, 100000)))
    if args.username:
        client.username_pw_set(args.username, args.password)
    print("Connecting to", args.host, args.port)
    client.connect(args.host, args.port)
    client.loop_start()

    try:
        if args.interval > 0:
            n = 0
            while args.count == 0 or n < args.count:
                time.sleep(args.interval)
                n += 1
                client.publish(args.topic, press_message()).wait_for_publish()
                print("press #%d -> %s" % (n, args.topic))
        else:
            print("Press Enter to press the button, 'q' + Enter to quit")
            n = 0
            for line in sys.stdin:
                if line.strip().lower() == 'q':
                    break
                n += 1
                client.publish(args.topic, press_message()).wait_for_publish()
                print("press #%d -> %s" % (n, args.topic))
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == '__main__':
    main()
