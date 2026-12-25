# Shared settings for the publisher and subscriber clients.

# ---------------------------------------------------------------
# >>> FILL IN THESE TWO VALUES <<<
MY_INITIALS = "NS"      # your initials, e.g. "NS"
MY_ID_LAST4 = "0895"    # last 4 digits of your ID, e.g. "9020"
# ---------------------------------------------------------------

BROKER = "broker.hivemq.com"
PORT = 1883
KEEPALIVE = 90          # seconds (default in paho is 60)

# Client IDs must stay fixed between runs: a persistent session
# (clean_session=False) is tied to the client ID.
PUB_CLIENT_ID = f"IoT_{MY_INITIALS}_{MY_ID_LAST4}_pub"
SUB_CLIENT_ID = f"IoT_{MY_INITIALS}_{MY_ID_LAST4}_sub"

# Topic + 2 subtopics ending with the last 4 ID digits,
# e.g. ID ...9020 -> iot/home_NS/sensor_90 and iot/home_NS/sensor_20
TOPIC = f"iot/home_{MY_INITIALS}"
SUBTOPICS = [f"{TOPIC}/sensor_{MY_ID_LAST4[:2]}",
             f"{TOPIC}/sensor_{MY_ID_LAST4[2:]}"]

# Last Will: published by the broker if the publisher disconnects unexpectedly
WILL_TOPIC = f"{TOPIC}/status"
WILL_MESSAGE = f"{PUB_CLIENT_ID} disconnected unexpectedly"

# Tests 1-5 from the presentation
TESTS = {
    1: dict(clean_session=True,  pub_qos=0, sub_qos=0),
    2: dict(clean_session=False, pub_qos=0, sub_qos=0),
    3: dict(clean_session=True,  pub_qos=1, sub_qos=1),
    4: dict(clean_session=False, pub_qos=1, sub_qos=1),
    5: dict(clean_session=False, pub_qos=0, sub_qos=1),
}
