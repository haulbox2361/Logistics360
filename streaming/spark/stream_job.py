"""Kafka -> Spark Structured Streaming -> PostgreSQL."""
from pyspark.sql import SparkSession
from transforms import clean_orders, clean_risk, clean_shipping

URL = "jdbc:postgresql://postgres:5432/logistics360"
PROPS = {"user": "logistics", "password": "logistics", "driver": "org.postgresql.Driver"}

spark = (SparkSession.builder.appName("logistics360")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.shuffle.partitions", "4").getOrCreate())


def start(topic, transform, table):
    src = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", "kafka:19092")
           .option("subscribe", topic)
           .option("startingOffsets", "earliest")
           .option("maxOffsetsPerTrigger", 20000).load())
    (transform(src).writeStream
        .foreachBatch(lambda df, _: df.write.jdbc(URL, table, mode="append", properties=PROPS))
        .option("checkpointLocation", "/checkpoints/" + topic)
        .trigger(processingTime="10 seconds").start())


# Topics must exist before Spark subscribes
admin = spark._jvm.org.apache.kafka.clients.admin
props = spark._jvm.java.util.Properties()
props.put("bootstrap.servers", "kafka:19092")
client = admin.AdminClient.create(props)
existing = client.listTopics().names().get()
for name in ["orders", "risk", "shipping"]:
    if not existing.contains(name):
        new = spark._jvm.java.util.ArrayList()
        new.add(admin.NewTopic(name, 1, 1))
        client.createTopics(new).all().get()
client.close()

start("orders", clean_orders, "orders_raw")
start("risk", clean_risk, "risk_raw")
start("shipping", clean_shipping, "shipping_raw")
spark.streams.awaitAnyTermination()
