# Lab 13: Kafka consumer lag that more workers didn't fix

**Runs on:** docker compose, Kafka 4.3 (KRaft, one broker). **Time:** 30-45 minutes. **Practises:** consumer groups, partitions, reading consumer lag, scaling consumers.

## The story

Orders go into a Kafka topic called `orders`, and a billing service reads them. Last month billing fell behind at peak, so the team scaled the billing workers from one to three. It didn't help: customers are still billed later and later, and the lag graph keeps climbing.

Each worker processes about 40 orders a second. The producer sends 60 a second. Three workers should be plenty.

## Start

```bash
./setup.sh
```

The first run pulls the Kafka and Python images and builds a small app image with the `confluent-kafka` client.

### Symptoms

- The `billing` consumer group's lag grows by about 20 messages every second.
- All three worker containers are running and healthy. None of them log errors.
- CPU on the workers is low.

### Your task

Get the billing group's total lag under 300 messages, with all three workers doing work and the producer still running, then run `./check.sh`. You can't make a worker process an order faster.

<details>
<summary>Hint 1: where to look</summary>

Describe the consumer group. It lists every partition, its lag and which consumer owns it.

```bash
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server kafka:9092 --describe --group billing
docker compose logs worker | grep assigned
```

</details>

<details>
<summary>Hint 2: the rule that matters</summary>

How many partitions does the topic have, and how many consumers in one group can read a single partition at the same time?

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server kafka:9092 --describe --topic orders
```

</details>

<details>
<summary>Solution</summary>

Nobody created the `orders` topic. The producer's first write made the broker auto-create it (`auto.create.topics.enable` defaults to true) with the broker's default `num.partitions`, which is 1 ([broker configs](https://kafka.apache.org/43/configuration/broker-configs/)).

Within a consumer group, each partition is consumed by exactly one consumer at a time ([Kafka design docs](https://kafka.apache.org/43/design/design/)). With one partition, one worker gets it and the other two are assigned nothing. You can see it in the worker logs (`assigned partitions: []`) and in the group description: one consumer ID owns partition 0. One worker does 40 orders a second against 60 coming in, so lag grows by 20 a second whatever the number of workers.

The fix is more partitions:

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server kafka:9092 --alter --topic orders --partitions 6
```

Within a few seconds the workers notice the new partitions (the lab sets `topic.metadata.refresh.interval.ms` to 5 seconds; the librdkafka default is 5 minutes), the group rebalances, each worker gets two partitions, and the backlog drains at about 60 messages a second. `./solution.sh` does this and waits.

Why 6 and not 3: partitions are the unit of parallelism, and you can add them later but never remove them. Six gives room to grow to six workers.

Things to know before doing this in production, all from the [Kafka operations docs](https://kafka.apache.org/43/operations/basic-kafka-operations/):

- **Key ordering changes.** The default partitioner maps a key to `hash(key) % partitions`. After the change, a customer's new orders can land on a different partition from their old ones, so for a while order per key isn't guaranteed. If ordering per key matters, drain the backlog first or create a new topic and migrate.
- **Existing data isn't moved.** The old backlog stays on partition 0, so one worker has to chew through it alone. That's why the drain takes a little longer than the arithmetic says.
- **`auto.offset.reset=latest` can lose messages.** Consumers that pick up a new partition with no committed offset start at the end, skipping anything written there before they noticed it. The lab's workers use `earliest`.

Also worth fixing: set `auto.create.topics.enable=false` on the brokers and create topics on purpose, with a partition count and replication factor someone chose.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Scale the workers to 8 with `docker compose up -d --scale worker=8`. How many are idle now, and why?
- Stop one worker (`docker stop lab-kafka-worker-1`) and watch the group rebalance. How long does its partition sit unconsumed?
- Make a worker sleep longer than `max.poll.interval.ms` (default 5 minutes in the Java client) in the middle of a message. What happens to its partitions?
- Read [queues and streaming](../../path/4-staff/queues-and-streaming.md) for what lag means, how to alert on it, and delivery guarantees.
