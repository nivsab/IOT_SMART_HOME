import paho.mqtt.client as mqtt
import time
import random
import sys
import csv
import datetime
from mqtt_init import *

# Hands-On 4 - based on cubes_test.py
# Usage:
#   python hands4_cubes.py monitor                 - continuous subscribe session (all cubes)
#   python hands4_cubes.py test1                   - Test 1: collect DHT data (10 min, 20 samples)
#   python hands4_cubes.py test2 <relay_topic>     - Test 2: RELAY ON / OFF
#   python hands4_cubes.py test3 <relay_topic>     - Test 3: BUTTON push alters RELAY state
# <relay_topic> is the "Sub topic" shown in the RELAY emulator window.

# broker settings (HiveMQ public server, from mqtt_init.py):
broker = broker_ip
port = int(broker_port)

# cubes topics (emulators)
DHT_topic = 'pr/home/5976397/sts'
button_topic = 'pr/home/button_123_YY/sts'
relay_topic = sys.argv[2] if len(sys.argv) > 2 else 'pr/home/relay/sts'
reed_topic = 'pr/home/reed/sts'     # set in class to your REED cube topic
light_topic = 'pr/home/light/sts'   # set in class to your LIGHT cube topic
monitor_topic = 'pr/home/#'

monitoring_time = 600   # Test 1: 10 min
samples_number = 20     # Test 1: 20 data samples
light_threshold = 100

mode = sys.argv[1] if len(sys.argv) > 1 else 'monitor'
relay_state = 0
reed_state = None
dht_samples = []
last_sample_time = 0

def relay_cmd(value):
        return ' {"type":"set_state", "action":"set_value", "addr":0, "cname":"ONOFF", "value":'+str(value)+'}'

def set_relay(client, value):
        global relay_state
        relay_state = value
        print("RELAY command ->", "ON" if value else "OFF")
        client.publish(relay_topic, relay_cmd(value))

# Event handlers - one per cube
def on_dht(client, m_decode):
        global last_sample_time
        # message format: 'Temperature: 22.5 Humidity: 75.3'
        parts = m_decode.split()
        temp, hum = float(parts[1]), float(parts[3])
        print("DHT event: temperature =", temp, "humidity =", hum)
        if mode == 'test1' and len(dht_samples) < samples_number:
                now = time.time()
                if now - last_sample_time >= monitoring_time / samples_number:
                        last_sample_time = now
                        dht_samples.append((datetime.datetime.now().strftime("%H:%M:%S"), temp, hum))
                        print("sample", len(dht_samples), "of", samples_number, "collected")

def on_button(client, m_decode):
        print("BUTTON event: pushed")
        if mode == 'test3':
                set_relay(client, 1 - relay_state)  # alter RELAY state on every push

def on_relay(client, m_decode):
        print("RELAY event: status message", m_decode)

def on_reed(client, m_decode):
        global reed_state
        if m_decode != reed_state:
                reed_state = m_decode
                print("REED event: state changed to", m_decode)
                set_relay(client, 1 - relay_state)  # alter RELAY state when magnetic field applied

def on_light(client, m_decode):
        value = float(''.join(c for c in m_decode if c.isdigit() or c == '.'))
        print("LIGHT event: intensity =", value)
        if value < light_threshold and relay_state == 0:
                set_relay(client, 1)
        elif value >= light_threshold and relay_state == 1:
                set_relay(client, 0)

handlers = {DHT_topic: on_dht, button_topic: on_button, relay_topic: on_relay,
            reed_topic: on_reed, light_topic: on_light}

def on_log(client, userdata, level, buf):
        print("log: "+buf)
def on_connect(client, userdata, flags, rc):
    if rc==0:
        print("connected OK")
        client.subscribe(monitor_topic)  # (re)subscribe on every connect - continuous session
    else:
        print("Bad connection Returned code=",rc)
def on_disconnect(client, userdata, flags, rc=0):
        print("DisConnected result code "+str(rc))
def on_message(client,userdata,msg):
        topic=msg.topic
        m_decode=str(msg.payload.decode("utf-8","ignore"))
        print("message from:"+topic, m_decode)
        if topic in handlers:
                try:
                        handlers[topic](client, m_decode)
                except (ValueError, IndexError):
                        print("can't parse message:", m_decode)

r=random.randrange(1,10000) # for creating unique client ID
clientname="IOT_test-"+str(r)
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, clientname, clean_session=True) # create new client instance

client.on_connect=on_connect  #bind call back function
client.on_disconnect=on_disconnect
#client.on_log=on_log
client.on_message=on_message
client.username_pw_set(username=username,password=password)

print("Connecting to broker ",broker)
client.connect(broker,port)     #connect to broker
client.loop_start()

try:
        if mode == 'test1':
                start = time.time()
                while time.time() - start < monitoring_time:
                        time.sleep(1)
                with open('dht_samples.csv', 'w', newline='') as f:
                        w = csv.writer(f)
                        w.writerow(['time', 'temperature', 'humidity'])
                        w.writerows(dht_samples)
                print(len(dht_samples), "samples saved to dht_samples.csv")
        elif mode == 'test2':
                time.sleep(2)
                input("Press Enter to send ON...")
                set_relay(client, 1)  # ON
                input("Press Enter to send OFF...")
                set_relay(client, 0)  # OFF
                time.sleep(2)
        else:  # monitor / test3 - endless, stop with Ctrl+C
                while True:
                        time.sleep(1)
except KeyboardInterrupt:
        pass

client.loop_stop()
client.disconnect() # disconnect
print("End of script run")
