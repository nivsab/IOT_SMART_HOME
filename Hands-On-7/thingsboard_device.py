"""Virtual ThingsBoard device - pushes telemetry over MQTT (Hands-On 7).

The device authenticates with its access token (MQTT username, no password)
and publishes JSON telemetry to v1/devices/me/telemetry, as in the
ThingsBoard getting-started guide.

Usage:
    python thingsboard_device.py --token <ACCESS_TOKEN>
    python thingsboard_device.py --token <ACCESS_TOKEN> --interval 2 --count 30
    python thingsboard_device.py --token <ACCESS_TOKEN> --high-every 5   # alarm test
    python thingsboard_device.py --token <ACCESS_TOKEN> --once 30        # one value
"""
import sys
import json
import time
import random
import argparse
import paho.mqtt.client as mqtt

TELEMETRY_TOPIC = 'v1/devices/me/telemetry'
ATTRIBUTES_TOPIC = 'v1/devices/me/attributes'


def read_sensor(n, args):
    """Simulated DHT sensor: temperature around --base, every --high-every
    sample jumps above the alarm threshold."""
    temperature = round(args.base + random.uniform(-2, 2), 1)
    if args.high_every and n % args.high_every == 0:
        temperature = round(args.threshold + random.uniform(1, 5), 1)
    humidity = round(random.uniform(40, 60), 1)
    return {"temperature": temperature, "humidity": humidity}


def main():
    parser = argparse.ArgumentParser(description="ThingsBoard virtual device")
    parser.add_argument('--token', required=True, help="device access token")
    parser.add_argument('--host', default='thingsboard.cloud',
                        help="thingsboard.cloud / eu.thingsboard.cloud / demo.thingsboard.io")
    parser.add_argument('--port', type=int, default=1883)
    parser.add_argument('--interval', type=float, default=5, help="seconds between samples")
    parser.add_argument('--count', type=int, default=0, help="number of samples (0 = endless)")
    parser.add_argument('--base', type=float, default=22, help="normal temperature")
    parser.add_argument('--threshold', type=float, default=25,
                        help="alarm threshold used by --high-every")
    parser.add_argument('--high-every', type=int, default=0,
                        help="every N-th sample is above the threshold (0 = never)")
    parser.add_argument('--once', type=float, help="publish one temperature value and exit")
    args = parser.parse_args()

    connected = []

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print("Connection refused:", reason_code, "- check the access token / host")
        else:
            connected.append(True)
            print("Connected to", args.host, args.port)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         "HO7_tb_device-" + str(random.randrange(1, 100000)))
    client.username_pw_set(args.token)  # ThingsBoard: token as username
    client.on_connect = on_connect
    print("Connecting to", args.host, args.port)
    client.connect(args.host, args.port)
    client.loop_start()

    for _ in range(50):
        if connected:
            break
        time.sleep(0.1)
    if not connected:
        client.loop_stop()
        sys.exit(1)

    client.publish(ATTRIBUTES_TOPIC, json.dumps(
        {"model": "Virtual DHT", "firmware": "1.0", "owner": "NS_0895"})).wait_for_publish()

    try:
        if args.once is not None:
            data = {"temperature": args.once}
            client.publish(TELEMETRY_TOPIC, json.dumps(data), qos=1).wait_for_publish()
            print("->", TELEMETRY_TOPIC, data)
        else:
            n = 0
            while args.count == 0 or n < args.count:
                n += 1
                data = read_sensor(n, args)
                client.publish(TELEMETRY_TOPIC, json.dumps(data), qos=1).wait_for_publish()
                print("#%d -> %s %s" % (n, TELEMETRY_TOPIC, data))
                if args.count == 0 or n < args.count:
                    time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == '__main__':
    main()
