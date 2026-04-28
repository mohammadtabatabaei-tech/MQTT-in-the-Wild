import paho.mqtt.client as mqtt
import threading
import time
from datetime import datetime, UTC
import json
import uuid
import os
import re

# ============================================================
# CONFIG
# ============================================================

ROOT_FILE_PATH = "data/txt/top_50_roots_20251123_101551.txt"
TOPIC_FILE_PATH = "data/txt/top_50_topics_20251123_101551.txt"

CAPTURE_MINUTES_ROOTS = 60
CAPTURE_MINUTES_TOPICS = 60

OUTPUT_DIR = "data/json"

BROKERS = {
    "HiveMQ": ("broker.hivemq.com", 1883),
    "EMQX": ("broker.emqx.io", 1883),
    "Mosquitto": ("test.mosquitto.org", 1883),
    "Shiftr": ("public.cloud.shiftr.io", 1883), # https://www.shiftr.io/try
}


# ============================================================
# DATA COLLECTION STRUCTURES
# ============================================================

messages_received = {name: [] for name in BROKERS.keys()}
message_counter = {name: 0 for name in BROKERS.keys()}


# ============================================================
# SUPPORT FUNCTIONS
# ============================================================

def load_list(filepath, is_root=False):
    items = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if ":" in line:
                base = line.split(":")[0].strip()
                if is_root:
                    items.append(f"{base}/#")
                else:
                    items.append(base)
    return items


def current_timestamp():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def classify_payload(raw_payload: bytes):
    try:
        text = raw_payload.decode("utf-8")
    except UnicodeDecodeError:
        return "binary", None
    stripped = text.strip()
    if stripped.lower() in ["true", "false"]:
        return "bool", stripped
    if re.match(r"^[+-]?\d+(\.\d+)?$", stripped):
        return "numeric", stripped
    try:
        json.loads(stripped)
        return "json", stripped
    except:
        pass
    if any(c.isprintable() for c in stripped):
        return "string", stripped
    return "unknown", stripped

# ============================================================
# MQTT COLLECTOR CLASS
# ============================================================

class MQTTCollector:
    def __init__(self, phase_name, brokers, topics):
        self.phase_name = phase_name
        self.brokers = brokers
        self.topics = topics
        self.threads = []
        self.clients = {}
    
    def make_on_connect(self, broker_name):
        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                print(f"[{broker_name}] ({self.phase_name}) connected → {len(self.topics)} topic")
                for t in self.topics:
                    client.subscribe(t)
            else:
                print(f"[{broker_name}] error connection rc={rc}")
        return on_connect

    def make_on_message(self, broker_name):
        def on_message(client, userdata, msg):
            raw = msg.payload
            ptype, decoded = classify_payload(raw)
            entry = {
                "timestamp": current_timestamp(),
                "phase": self.phase_name,
                "broker": broker_name,
                "topic": msg.topic,
                "qos": msg.qos,
                "retain": msg.retain,
                "dup": getattr(msg, "dup", False),
                "payload_length": len(raw),
                "payload_type": ptype,
                "payload_preview_hex": raw[:20].hex(" ")
            }
            if decoded:
                entry["payload_text"] = decoded[:200]

            messages_received[broker_name].append(entry)
            message_counter[broker_name] += 1
        return on_message

    # ---- CLIENT'S THREAD  ----
    def _start_client(self, broker_name, host, port):
        client_id = f"{self.phase_name}_{broker_name}_{uuid.uuid4().hex[:6]}"
        client = mqtt.Client(
            client_id=client_id,
            userdata={"broker_name": broker_name},
            protocol=mqtt.MQTTv311,
            clean_session=True
        )

        # --- AUTHENTICATION FOR SHIFTR BROKER---
        if broker_name == "Shiftr":
            client.username_pw_set("public", "public") 

        client.on_connect = self.make_on_connect(broker_name)
        client.on_message = self.make_on_message(broker_name)

        self.clients[broker_name] = client

        try:
            client.connect(host, port, 60)
            client.loop_forever()
        except Exception as e:
            print(f"[{broker_name}] connection error: {e}")


    # ---- START ----
    def start(self): 
        for broker_name, (host, port) in self.brokers.items():
            t = threading.Thread(
                target=self._start_client,
                args=(broker_name, host, port)
            )
            t.daemon = True
            t.start()
            self.threads.append(t)

    # ---- STOP ----
    def stop(self):
        for name, client in self.clients.items():
            try:
                client.disconnect()
                client.loop_stop()
                print(f" - {name} disconnesso.")
            except:
                pass
        self.clients.clear()


# ============================================================
# CAPTURE FUNCTION
# ============================================================

def capture_for(minutes, phase):
    print(f"\n Start fase {phase} for {minutes} minutes...")
    time.sleep(minutes * 60)
    print(f"End fase {phase}\n")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ---- FASE ROOTS ----
    root_topics = load_list(ROOT_FILE_PATH, is_root=True)
    roots_collector = MQTTCollector("ROOTS", BROKERS, root_topics)
    roots_collector.start()

    capture_for(CAPTURE_MINUTES_ROOTS, "ROOTS")

    roots_collector.stop()
    time.sleep(2)

    # ---- FASE TOPICS ----
    topics = load_list(TOPIC_FILE_PATH, is_root=False)
    topics_collector = MQTTCollector("TOPICS", BROKERS, topics)
    topics_collector.start()

    capture_for(CAPTURE_MINUTES_TOPICS, "TOPICS")

    topics_collector.stop()

    # ---- RESCUE ----
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("\nSaving risults...")

    for broker in BROKERS.keys():
        fname = os.path.join(OUTPUT_DIR, f"mqtt_capture_{broker}_{timestamp}.json")
        with open(fname, "w", encoding="utf-8") as f:
            json.dump(messages_received[broker], f, indent=2, ensure_ascii=False)
        print(f"{fname} ({message_counter[broker]} messages)")
