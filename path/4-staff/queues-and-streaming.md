# Queues and streaming

Part of the [data track](../../tracks/data.md). **Prerequisites:** [data stores](../2-intermediate/data-stores.md) and [distributed systems at staff level](distributed-systems-at-scale.md) (retries, backpressure, exactly-once). **Lab:** [13: Kafka consumer lag](../../labs/13-kafka-consumer-lag/).

Asynchronous messaging sits between most services in a large system: orders to billing, clicks to analytics, database changes to search indexes. It turns a slow or broken consumer into a backlog instead of an outage, which is the point, and also the risk: the backlog is quiet until it's hours deep. Staff interviews use queues to test whether you know what's actually guaranteed (ordering, delivery, durability) and how you'd run them: what to alert on, how to drain a backlog, what to do with a poison message.

## How it works underneath

### Queues and logs are different things

- **A queue** (RabbitMQ, SQS, a Redis list) hands each message to one consumer and deletes it once acknowledged. Consumers compete for messages. There's no going back: once acked, it's gone.
- **A log** (Kafka, Kinesis, Redis Streams, Pulsar) appends messages to an ordered, retained sequence. Consumers track their own position (an **offset**). Many independent consumer groups can read the same data, and a group can rewind and replay as long as the data is retained.

Use a queue for work distribution (send this email, resize this image). Use a log when several systems need the same events, when you need replay, or when order per key matters.

### Delivery guarantees

| Guarantee | What it means | How you get it |
|---|---|---|
| At most once | may be lost, never duplicated | ack or commit before processing; Redis Pub/Sub is at-most-once by design ([Redis Pub/Sub](https://redis.io/docs/latest/develop/pubsub/)) |
| At least once | never lost, may be duplicated | ack or commit after processing; the default for SQS standard queues, which say a message may be delivered more than once ([SQS standard queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html)) |
| Exactly once | the effect happens once | at-least-once delivery plus idempotent or transactional processing |

"Exactly once" in a broker's docs always has a scope. Kafka's idempotent producer stops retries from writing duplicates into the log, and transactions make read-process-write between Kafka topics atomic. Neither stops your consumer from charging a card twice if it crashes after the charge and before committing the offset. For side effects outside the broker, you need idempotency keys (see [coding solutions: idempotent payment handler](../../interview/coding-solutions.md#5-idempotent-payment-handler)) or an outbox. The [distributed systems page](distributed-systems-at-scale.md#exactly-once-is-a-property-of-the-whole-system) makes the general point.

### Kafka: partitions, replicas and acks

- A **topic** is split into **partitions**. Each partition is an ordered, append-only log. Messages with the same key go to the same partition, and Kafka guarantees a consumer reads a partition's messages in the order they were written ([Kafka introduction](https://kafka.apache.org/43/getting-started/introduction/)). There's no order across partitions.
- Each partition has a **leader** and follower replicas on other brokers. Followers that are caught up form the **in-sync replica set (ISR)**.
- The producer's `acks` setting picks the durability: `acks=0` doesn't wait, `acks=1` waits for the leader only, `acks=all` waits for the full ISR. The current Java producer defaults are `acks=all` and `enable.idempotence=true` ([producer configs](https://kafka.apache.org/43/configuration/producer-configs/)).
- `min.insync.replicas` sets how many replicas must be in the ISR for an `acks=all` write to succeed ([Kafka design](https://kafka.apache.org/43/design/design/)). The broker default is 1, and so is `default.replication.factor` ([broker configs](https://kafka.apache.org/43/configuration/broker-configs/)). The common production setting is replication factor 3 with `min.insync.replicas=2`: one broker can be down and writes continue; two down and writes stop instead of risking loss.
- `unclean.leader.election.enable` defaults to false: an out-of-sync replica won't become leader, which favours consistency over availability. Turning it on can lose acknowledged messages.
- Retention is by time (`log.retention.hours`, default 168, one week) or size. **Compacted** topics keep the latest value per key instead, which suits changelogs and state.

### Consumer groups, offsets and rebalancing

- Consumers with the same `group.id` share the work. Each partition is consumed by exactly one member of a group at a time ([Kafka design](https://kafka.apache.org/43/design/design/)), so **the partition count caps the group's parallelism**. More consumers than partitions means idle consumers. That's lab 13.
- A consumer commits the offset of the next message it wants. Commit after processing for at-least-once. Auto-commit commits on a timer whatever the consumer has fetched. If processing happens off the poll loop (worker threads, async calls), that can be ahead of what's finished, and a crash loses those messages. Storing offsets only after processing avoids it (the lab's workers do this).
- **Lag** for a partition is the log-end offset minus the group's committed offset.
- When members join, leave or time out, the group **rebalances**. With the classic protocol, partitions can stop being consumed during a rebalance. A consumer that doesn't call `poll()` within `max.poll.interval.ms` (default 5 minutes) is considered failed and its partitions are reassigned ([consumer configs](https://kafka.apache.org/43/configuration/consumer-configs/)), so one slow message can cause a rebalance, then another, as the next consumer hits the same message.
- Since Kafka 4.0, the new consumer rebalance protocol (KIP-848) is generally available. It's fully incremental and doesn't need a group-wide stop, which cuts rebalance times ([consumer rebalance protocol](https://kafka.apache.org/43/operations/consumer-rebalance-protocol/)).

### Adding partitions

You can add partitions to a topic but not remove them. The Kafka operations docs list the side effects: keys can map to different partitions afterwards (breaking per-key order for a while), existing data isn't moved, and consumers with `auto.offset.reset=latest` can skip messages written to new partitions before they notice them ([basic operations](https://kafka.apache.org/43/operations/basic-kafka-operations/)). Pick a partition count with headroom at creation, and turn off `auto.create.topics.enable` so topics aren't created by accident with one partition.

### Redis as a queue

- **Lists** (`LPUSH` and `BRPOP`): a simple work queue. A message popped by a consumer that then crashes is lost, unless you use the move-to-a-processing-list pattern (`LMOVE`).
- **Pub/Sub:** fire and forget, at most once. Subscribers that are disconnected miss messages.
- **Streams** (`XADD`, `XREADGROUP`, `XACK`): a log with consumer groups. Delivered but unacknowledged messages sit in a pending entries list, and `XAUTOCLAIM` lets another consumer take over messages that have been pending too long ([Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/)). Bounded by memory; trim with `MAXLEN`.

Redis is a good queue when the data fits in memory and losing the last second on a crash is acceptable (see [persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)).

### RabbitMQ and SQS

- **RabbitMQ** routes messages through exchanges to queues. Consumers ack each message; `prefetch` limits how many unacked messages a consumer holds ([consumer acknowledgements](https://www.rabbitmq.com/docs/confirms)). Quorum queues, replicated with Raft, are the recommended type when you need a replicated, highly available queue ([quorum queues](https://www.rabbitmq.com/docs/quorum-queues)).
- **SQS** hides a received message for the **visibility timeout** (default 30 seconds, extendable up to 12 hours from first receipt) and redelivers it if it isn't deleted in time ([visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)). If processing takes longer than the timeout, a second consumer gets the same message while the first is still working. A redrive policy moves a message to a dead-letter queue after `maxReceiveCount` receives ([dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)). FIFO queues preserve order and add exactly-once processing within their scope, with message groups for parallelism ([FIFO queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fifo-queues.html)).

## Running it

### What to alert on

- **Lag in time, not just messages.** "50,000 messages behind" means nothing without the rate. Alert on the age of the oldest unprocessed message, or lag divided by consume rate (estimated time to catch up), against what the business can tolerate. For SQS, `ApproximateAgeOfOldestMessage` is the metric.
- **Lag growing, not lag existing.** Bursts are what the queue is for. Alert when lag has grown steadily for a sustained window, or when the time to catch up exceeds the retention period (data will be deleted before it's read).
- **Dead-letter queue depth above zero,** with an owner who looks at it.
- **Under-replicated partitions** and partitions with no leader (offline) on Kafka brokers; ISR shrinking.
- **Consumer group with no active members** while the topic still receives data.
- **Producer errors and retries.** A producer silently buffering in memory because the broker is unreachable is a delayed data-loss event.

### Draining a backlog

1. Check the consumer is actually healthy now. Draining into a still-broken consumer only moves the problem.
2. Find the bottleneck. More consumers only help up to the partition count, and only if the consumer's downstream (a database, an API) can take more load. Scaling consumers can turn a lag problem into a database outage.
3. If you have to scale past the partition count, add partitions (with the caveats above) or process in parallel inside each consumer while preserving per-key order.
4. If old messages have no value any more (stale notifications), skip them deliberately: reset the group's offsets to a timestamp with `kafka-consumer-groups.sh --reset-offsets --to-datetime`, with the consumers stopped. Write down what was skipped.
5. Watch the downstream while draining, and drain at a rate it can take.

### Poison messages

A message that crashes the consumer every time is redelivered forever: the partition (or queue) stops while everything behind it waits. Handle it explicitly: catch the error, retry a few times with backoff, then send the message to a dead-letter topic or queue with the error attached, and move on. Have a tool to inspect and replay the dead letters after a fix.

### Ordering versus throughput

Strict order costs parallelism: one partition, one consumer. Most systems need order only per entity (per customer, per account), so key by that entity and spread entities over many partitions. A consumer that processes messages in parallel threads breaks per-partition order unless it shards work by key inside the process.

### The outbox pattern

Writing to the database and publishing to Kafka are two systems; one can succeed and the other fail. The outbox pattern writes the event to an `outbox` table in the same database transaction as the business change, and a separate relay (often change data capture, such as Debezium reading the database log) publishes it. The event is published at least once, so consumers still need to be idempotent.

## Debug commands and what to look for

```bash
# Kafka: who owns which partition, and lag per partition
kafka-consumer-groups.sh --bootstrap-server $B --describe --group billing
#   CONSUMER-ID "-" on a partition: nobody is consuming it
#   lag growing on one partition only: a hot key or a stuck consumer
kafka-consumer-groups.sh --bootstrap-server $B --describe --group billing --members --verbose

# topic layout, leaders and ISR
kafka-topics.sh --bootstrap-server $B --describe --topic orders
kafka-topics.sh --bootstrap-server $B --describe --under-replicated-partitions
kafka-topics.sh --bootstrap-server $B --describe --unavailable-partitions

# read a few messages without joining the group
kafka-console-consumer.sh --bootstrap-server $B --topic orders --from-beginning --max-messages 5 \
  --property print.key=true --property print.partition=true --property print.offset=true

# skip a backlog (consumers stopped first); --dry-run shows the plan
kafka-consumer-groups.sh --bootstrap-server $B --group billing --topic orders \
  --reset-offsets --to-datetime 2026-12-06T10:00:00.000 --dry-run

# Redis Streams
redis-cli XINFO GROUPS orders          # lag and pending per group
redis-cli XPENDING orders billing      # unacked messages, oldest id, per-consumer counts

# SQS
aws sqs get-queue-attributes --queue-url $Q --attribute-names \
  ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible RedrivePolicy
```

## Failure scenarios

1. **Scaling consumers doesn't help.** The topic was auto-created with one partition; two of three consumers are idle. Fix: add partitions, create topics explicitly, alert on members without assignments. (Lab 13.)
2. **Rebalance storm.** One message takes longer than `max.poll.interval.ms`; the consumer is kicked out, the next consumer gets the partition and the same message, and the group rebalances every few minutes while lag grows. Fix: bound processing time per message, smaller `max.poll.records`, move slow work off the poll loop, and a dead-letter path.
3. **Duplicate charges after a deploy.** Consumers were killed mid-batch during a rolling deploy; offsets for processed messages weren't committed, so the new pods reprocessed them. Fix: idempotent processing keyed by event ID; commit on graceful shutdown.
4. **Hot partition.** One very large customer's events all hash to one partition; its consumer is at 100% while the rest idle. Fix: a better key (customer plus a sub-key where order allows), or a dedicated topic for the big tenant.
5. **Data deleted before it was read.** A consumer was down over a long weekend; retention was 3 days. Fix: alert on time-to-catch-up versus retention, longer retention on critical topics, and a replay source.
6. **Writes stop when a broker dies.** Replication factor 2 with `min.insync.replicas=2`: losing one broker leaves one in-sync replica and `acks=all` producers get errors. Fix: replication factor 3 with min ISR 2.
7. **SQS messages processed twice in parallel.** Processing sometimes takes 45 seconds with a 30-second visibility timeout; a second worker receives the same message. Fix: visibility timeout above the worst-case processing time, extend it from the worker for long jobs, and idempotent handlers.
8. **The cache-backed queue that lost a day.** A Redis list used as a job queue, with persistence off, restarted after an OOM kill. Fix: persistence on, `maxmemory` with `noeviction` for a queue (you want errors, not silently evicted jobs), or a durable broker.

## Interview questions

1. What's the difference between a message queue and a log like Kafka? When would you choose each? `medium`

   <details>
   <summary>Answer</summary>

   A queue delivers each message to one consumer and deletes it on ack; it's for distributing work. A log retains an ordered sequence; each consumer group keeps its own offset, so many consumers can read the same events and replay them. Choose a queue for jobs where each task is done once and order doesn't matter much (emails, thumbnails). Choose a log when several systems need the same events, when you need replay (rebuild a search index), or when order per key matters (account events).

   </details>

2. You scaled a consumer group from 3 to 12 instances and throughput didn't change. Why? `medium`

   <details>
   <summary>Answer</summary>

   Each partition is consumed by at most one member of a group, so with 3 (or fewer) partitions, 9 or more consumers sit idle. Confirm with `kafka-consumer-groups.sh --describe`. Fixes: add partitions (knowing it changes key-to-partition mapping), or parallelise inside each consumer while keeping per-key order. Also check the bottleneck isn't downstream: if the consumers wait on a database, more consumers won't help either.

   </details>

3. How do you get exactly-once processing when a Kafka consumer writes to a database? `hard`

   <details>
   <summary>Answer</summary>

   Example answer: Kafka's idempotent producer and transactions cover writes into Kafka, not a database. For a database sink I'd make the write idempotent: use the event ID (or topic, partition and offset) as a unique key and upsert, so reprocessing is harmless. Even stronger: store the consumer's offset in the same database transaction as the result, and on startup seek to the stored offset instead of using Kafka's committed offset. Then the result and the position commit atomically. For side effects outside any database, like a payment API, pass an idempotency key the provider honours.

   </details>

4. What do `acks=all` and `min.insync.replicas` do together? What happens with replication factor 3 and min ISR 2 when two brokers fail? `medium`

   <details>
   <summary>Answer</summary>

   `acks=all` makes the leader wait until all in-sync replicas have the write before acknowledging. `min.insync.replicas` is the minimum size of the ISR for such a write to be accepted. With RF 3 and min ISR 2, one broker can fail and writes continue with two in-sync copies. If two fail, only one replica is in sync, so `acks=all` producers get `NotEnoughReplicas` errors: the topic becomes unwritable rather than accepting writes that exist on only one disk. Reads from the remaining leader still work.

   </details>

5. Consumer lag is 2 million messages. Is that bad? What do you alert on? `medium`

   <details>
   <summary>Answer</summary>

   Depends on the rate and the business tolerance. At 100,000 messages a second it's 20 seconds behind; at 100 a second it's five and a half hours. I'd alert on lag expressed as time (age of the oldest unprocessed message, or lag divided by consume rate) against a target such as "billing within 5 minutes", and on sustained growth. Plus a separate alert when time-to-catch-up approaches retention, because then data will be deleted unread.

   </details>

6. A single message keeps crashing your consumer. What happens and how do you design for it? `medium`

   <details>
   <summary>Answer</summary>

   It's redelivered after every crash, so the partition is stuck behind it and lag grows on that partition only. With Kafka it can also trigger repeated rebalances. Design: catch errors per message, retry a bounded number of times with backoff, then publish the message and the error to a dead-letter topic and commit past it. Alert on dead-letter depth, keep a tool to inspect and replay, and make sure a schema change or bad producer can't fill the dead-letter topic silently.

   </details>

7. What does the SQS visibility timeout do, and how can it cause duplicates? `easy`

   <details>
   <summary>Answer</summary>

   When a consumer receives a message, SQS hides it for the visibility timeout (default 30 seconds). If the consumer deletes it in time, it's gone; if not, it becomes visible and another consumer receives it. If processing takes longer than the timeout, two consumers process the same message. Set the timeout above worst-case processing time, extend it from long-running workers, and make handlers idempotent anyway, because standard queues are at-least-once.

   </details>

8. How would you migrate a topic from 6 to 24 partitions without breaking per-customer ordering? `hard`

   <details>
   <summary>Answer</summary>

   Example answer: Adding partitions in place changes `hash(key) % n`, so a customer's new events could be consumed before their older events on the old partition. Two approaches. One: pause producers briefly, let consumers drain to zero lag, add partitions, then resume; once the old partitions are empty, nothing old is left to overtake. Two, with no pause: create a new 24-partition topic, have producers switch to it, and have consumers finish the old topic fully before reading the new one (or per-key, check a watermark). I'd also check every consumer group, because each one needs to drain, and any consumer with `auto.offset.reset=latest` would skip early messages on new partitions.

   </details>

9. Why put the outbox table in the same database as the business data? `hard`

   <details>
   <summary>Answer</summary>

   So the business change and the event are committed in one local transaction: either both exist or neither does. Publishing to Kafka directly after the commit can fail (or the process can crash in between), losing the event; publishing before the commit can announce a change that then rolls back. A relay or CDC process reads the outbox and publishes, retrying until it succeeds, so delivery is at least once and consumers deduplicate by event ID.

   </details>

10. Redis Pub/Sub, Redis Streams or Kafka for: a live dashboard, a job queue, an audit log? `medium`

    <details>
    <summary>Answer</summary>

    Live dashboard: Pub/Sub is fine; a missed update is replaced by the next one, and at-most-once is acceptable. Job queue: Redis Streams with consumer groups, acks and `XAUTOCLAIM` for crashed workers, if the volume fits in memory and the jobs aren't irreplaceable; otherwise a durable broker. Audit log: Kafka with replication factor 3, `acks=all`, long or infinite retention (or tiered storage), because it must not lose data and may need replay years later.

    </details>

## Links

- Kafka docs: [design](https://kafka.apache.org/43/design/design/), [operations](https://kafka.apache.org/43/operations/basic-kafka-operations/), [consumer rebalance protocol](https://kafka.apache.org/43/operations/consumer-rebalance-protocol/)
- [Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/)
- [RabbitMQ consumer acknowledgements and publisher confirms](https://www.rabbitmq.com/docs/confirms)
- [Amazon SQS developer guide](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- AWS Builders' Library: [avoiding insurmountable queue backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/)
