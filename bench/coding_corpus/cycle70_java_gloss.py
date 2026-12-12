#!/usr/bin/env python3
"""Cycle 70 Java concurrent class-level purpose gloss (SPEC 12.70).

Self-authored gloss, same rule as cycles 47-69: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 88 class-level subjects of
java.util.concurrent (62), java.util.concurrent.atomic (16) and
java.util.concurrent.locks (10), none glossed before. Nothing
outside the named scope is glossed. Sealed fresh17 (8 symptom
queries inside the scope) prices it; in-set prices dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle70_java_gloss.py [all|concurrent|atomic-locks]
       [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss70" / "facts.tsv"

_GLOSS = """
java.util.concurrent::AbstractExecutorService|Base class providing default implementations for an executor service
java.util.concurrent::ArrayBlockingQueue|Bounded blocking queue backed by an array holding elements in first in first out order
java.util.concurrent::BlockingDeque|Deque that blocks when retrieving from an empty deque or adding to a full one
java.util.concurrent::BlockingQueue|Queue that blocks producers and consumers when full or empty while waiting to insert or retrieve elements
java.util.concurrent::BrokenBarrierException|Exception thrown when a thread waits at a barrier that is broken or reset
java.util.concurrent::Callable|Task that returns a result and can throw a checked exception when called
java.util.concurrent::CancellationException|Exception thrown when a task or operation is cancelled
java.util.concurrent::CompletableFuture|Future representing an asynchronous computation that can be chained completed manually and combined with other stages
java.util.concurrent::CompletionException|Exception wrapping a failure from an asynchronous computation stage
java.util.concurrent::CompletionService|Service decoupling submission of asynchronous tasks from taking their completed results in completion order
java.util.concurrent::CompletionStage|Stage of an asynchronous computation that can trigger dependent actions when it completes
java.util.concurrent::ConcurrentHashMap|Thread safe hash map supporting concurrent reads and updates without locking the whole map
java.util.concurrent::ConcurrentLinkedDeque|Unbounded thread safe deque based on linked nodes for concurrent access
java.util.concurrent::ConcurrentLinkedQueue|Unbounded thread safe queue based on linked nodes for concurrent access
java.util.concurrent::ConcurrentMap|Map providing thread safe atomic operations such as put if absent and replace
java.util.concurrent::ConcurrentNavigableMap|Concurrent map with navigable sorted key operations
java.util.concurrent::ConcurrentSkipListMap|Thread safe sorted map based on a skip list for concurrent access
java.util.concurrent::ConcurrentSkipListSet|Thread safe sorted set based on a skip list for concurrent access
java.util.concurrent::CopyOnWriteArrayList|Thread safe list copying its array on every write so readers never block
java.util.concurrent::CopyOnWriteArraySet|Thread safe set backed by a copy on write array list
java.util.concurrent::CountDownLatch|Synchronizer letting threads wait until a count of events reaches zero
java.util.concurrent::CountedCompleter|Fork join task that triggers a completion action when its pending count reaches zero
java.util.concurrent::CyclicBarrier|Synchronizer letting a group of threads wait for each other at a barrier point repeatedly
java.util.concurrent::DelayQueue|Blocking queue of delayed elements that can only be taken after their delay expires
java.util.concurrent::Delayed|Element with a remaining delay before it becomes available
java.util.concurrent::Exchanger|Synchronization point where two threads exchange objects with each other
java.util.concurrent::ExecutionException|Exception wrapping the cause of a failed asynchronous task execution
java.util.concurrent::Executor|Object that executes submitted runnable tasks possibly in another thread
java.util.concurrent::ExecutorCompletionService|Completion service running submitted tasks on an executor and queueing their futures as they finish
java.util.concurrent::ExecutorService|Thread pool service that executes tasks asynchronously and manages shutdown
java.util.concurrent::Executors|Factory class creating thread pools executor services and thread factories
java.util.concurrent::Flow|Reactive streams interfaces for publishers subscribers and subscriptions with backpressure
java.util.concurrent::ForkJoinPool|Thread pool for fork join tasks using work stealing to balance parallel computation
java.util.concurrent::ForkJoinTask|Task running in a fork join pool that can fork subtasks and join their results
java.util.concurrent::ForkJoinWorkerThread|Thread managed by a fork join pool executing fork join tasks
java.util.concurrent::Future|Result of an asynchronous computation that can be checked cancelled and retrieved when done
java.util.concurrent::FutureTask|Cancellable asynchronous computation wrapping a callable or runnable as a future
java.util.concurrent::LinkedBlockingDeque|Bounded blocking deque based on linked nodes
java.util.concurrent::LinkedBlockingQueue|Blocking queue based on linked nodes with an optional capacity bound
java.util.concurrent::LinkedTransferQueue|Unbounded transfer queue where producers can wait for consumers to receive elements
java.util.concurrent::Phaser|Reusable synchronization barrier for threads arriving in phases with dynamic registration
java.util.concurrent::PriorityBlockingQueue|Unbounded blocking queue ordering elements by priority or comparator
java.util.concurrent::RecursiveAction|Fork join task that returns no result and splits work into subtasks
java.util.concurrent::RecursiveTask|Fork join task that returns a result and splits work into subtasks
java.util.concurrent::RejectedExecutionException|Exception thrown when an executor cannot accept a submitted task
java.util.concurrent::RejectedExecutionHandler|Handler deciding what happens when an executor rejects a submitted task
java.util.concurrent::RunnableFuture|Future that is also runnable so it can be executed by a thread
java.util.concurrent::RunnableScheduledFuture|Scheduled future that is also runnable
java.util.concurrent::ScheduledExecutorService|Executor service scheduling tasks to run after a delay or periodically at a fixed rate
java.util.concurrent::ScheduledFuture|Future of a scheduled delayed or periodic task
java.util.concurrent::ScheduledThreadPoolExecutor|Thread pool executor that schedules delayed and periodic tasks
java.util.concurrent::Semaphore|Synchronizer limiting concurrent access to a resource with a set of permits
java.util.concurrent::StructureViolationException|Exception thrown when a structured task scope is used in violation of its structure
java.util.concurrent::StructuredTaskScope|Scope managing a group of concurrent subtasks as one unit with structured lifetime
java.util.concurrent::SubmissionPublisher|Reactive streams publisher submitting items to subscribers with buffering
java.util.concurrent::SynchronousQueue|Blocking queue with no capacity where each insert waits for a matching removal
java.util.concurrent::ThreadFactory|Factory creating new threads on demand for an executor
java.util.concurrent::ThreadLocalRandom|Random number generator isolated per thread for concurrent use without contention
java.util.concurrent::ThreadPoolExecutor|Thread pool executing tasks with configurable core size queue and rejection policy
java.util.concurrent::TimeUnit|Unit of time granularity such as seconds or milliseconds for timeouts and delays
java.util.concurrent::TimeoutException|Exception thrown when an operation blocks longer than its timeout
java.util.concurrent::TransferQueue|Blocking queue where producers can transfer elements directly to waiting consumers
java.util.concurrent.atomic::AtomicBoolean|Boolean value updated atomically for thread safe flags
java.util.concurrent.atomic::AtomicInteger|Integer value updated atomically for a thread safe counter without locks
java.util.concurrent.atomic::AtomicIntegerArray|Array of integers each updated atomically
java.util.concurrent.atomic::AtomicIntegerFieldUpdater|Updater performing atomic updates on a volatile int field of objects
java.util.concurrent.atomic::AtomicLong|Long value updated atomically for a thread safe counter without locks
java.util.concurrent.atomic::AtomicLongArray|Array of longs each updated atomically
java.util.concurrent.atomic::AtomicLongFieldUpdater|Updater performing atomic updates on a volatile long field of objects
java.util.concurrent.atomic::AtomicMarkableReference|Object reference paired with a mark bit updated atomically together
java.util.concurrent.atomic::AtomicReference|Object reference updated atomically for lock free sharing between threads
java.util.concurrent.atomic::AtomicReferenceArray|Array of object references each updated atomically
java.util.concurrent.atomic::AtomicReferenceFieldUpdater|Updater performing atomic updates on a volatile reference field of objects
java.util.concurrent.atomic::AtomicStampedReference|Object reference paired with an integer stamp updated atomically to detect ABA changes
java.util.concurrent.atomic::DoubleAccumulator|Accumulator maintaining a double value updated with a function under contention
java.util.concurrent.atomic::DoubleAdder|Adder maintaining a double sum with low contention for frequent concurrent updates
java.util.concurrent.atomic::LongAccumulator|Accumulator maintaining a long value updated with a function under contention
java.util.concurrent.atomic::LongAdder|Adder maintaining a long sum with low contention for frequent concurrent updates
java.util.concurrent.locks::AbstractOwnableSynchronizer|Base class for synchronizers owned exclusively by a thread
java.util.concurrent.locks::AbstractQueuedLongSynchronizer|Base class for synchronizers using a queued long state
java.util.concurrent.locks::AbstractQueuedSynchronizer|Base class for locks and synchronizers using a queue of waiting threads and an atomic state
java.util.concurrent.locks::Condition|Condition variable associated with a lock for waiting and signalling between threads
java.util.concurrent.locks::Lock|Lock providing explicit locking and unlocking more flexible than synchronized blocks
java.util.concurrent.locks::LockSupport|Utilities for parking and unparking threads as a building block for synchronizers
java.util.concurrent.locks::ReadWriteLock|Lock allowing many concurrent readers or one exclusive writer
java.util.concurrent.locks::ReentrantLock|Reentrant mutual exclusion lock that the holding thread can acquire repeatedly
java.util.concurrent.locks::ReentrantReadWriteLock|Reentrant read write lock allowing concurrent readers and one writer
java.util.concurrent.locks::StampedLock|Lock with optimistic read stamps as well as read and write modes
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "concurrent" and not _subj.startswith(
            "java.util.concurrent::"):
        continue
    if SCOPE == "atomic-locks" and _subj.startswith(
            "java.util.concurrent::"):
        continue
    GLOSS[_subj] = _text


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in GLOSS:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(GLOSS), (
        set(GLOSS) - set(title_alias))
    out = list(rows)
    for subj in sorted(GLOSS):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {GLOSS[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss70-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
