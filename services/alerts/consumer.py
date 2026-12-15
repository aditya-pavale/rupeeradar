"""Alerts service: consumes the Kafka 'alerts' topic and logs high-risk transactions."""
import json, os, time
from kafka import KafkaConsumer
from kafka.errors import KafkaError

for attempt in range(60):  # Kafka can take a while to boot
    try:
        consumer = KafkaConsumer("alerts", bootstrap_servers=os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092"),
                                 group_id="alerts", auto_offset_reset="earliest",
                                 value_deserializer=lambda b: json.loads(b))
        break
    except KafkaError:
        time.sleep(2)
else:
    raise SystemExit("Kafka not reachable")
print("alerts consumer started", flush=True)
for msg in consumer:
    e = msg.value
    print(f"ALERT user={e['user']} amount={e['amount']} risk={e['risk']} offset={msg.offset}", flush=True)
