#!/usr/bin/env python3
"""Cycle 57 Java long-tail purpose gloss (SPEC 12.57).

Self-authored gloss, same rule as cycles 47/48: written from
general Java library knowledge, no external text copied or
consulted. Scope is explicit and bounded -- the next tranche
past the cycle-47/48 common-API table (277 glossed subjects):
concurrency basics a working programmer reaches for
(Executors/ExecutorService, Future, CompletableFuture core,
CountDownLatch, CyclicBarrier, Semaphore, ConcurrentHashMap,
BlockingQueue, atomic counters), exact arithmetic
(BigDecimal/BigInteger core), the java.nio.file Files/Path
remainder, zip checksums and gzip streams, and the
Duration/Instant remainder. The rest of the roughly 12,700
unglossed subjects (security, text, net, reflect, foreign,
chrono internals, ...) are out of scope this cycle; coverage
claims are limited to the names in PURPOSE below.

Transform: read out-java-std-pregloss57/facts.tsv (the adopted
cycle-48 form, preserved byte-identically), append one
`purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle57_java_gloss.py [src_facts] [out_dir]
Defaults: out-java-std-pregloss57/facts.tsv ->
out-java-std-gloss57/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
java.util.concurrent.Executors::newFixedThreadPool|Creates a thread pool that reuses a fixed number of worker threads
java.util.concurrent.Executors::newCachedThreadPool|Creates a thread pool that creates threads as needed and reuses idle ones
java.util.concurrent.Executors::newSingleThreadExecutor|Creates an executor that runs tasks one at a time on a single worker thread
java.util.concurrent.Executors::newScheduledThreadPool|Creates a thread pool that can run tasks after a delay or repeatedly
java.util.concurrent.ExecutorService::submit|Sends a task to the executor for background execution and returns a handle for its result
java.util.concurrent.Executor::execute|Runs a command in the background at some point in the future
java.util.concurrent.ExecutorService::shutdown|Starts an orderly shutdown where already submitted tasks still run but new ones are refused
java.util.concurrent.ExecutorService::shutdownNow|Tries to stop all actively executing tasks and returns the ones still waiting
java.util.concurrent.ExecutorService::awaitTermination|Blocks until all tasks finish after shutdown, or a timeout passes
java.util.concurrent.ExecutorService::invokeAll|Runs a collection of tasks and waits until every one of them completes
java.util.concurrent.Future::get|Waits if necessary for the background computation to finish, then returns its result
java.util.concurrent.Future::cancel|Attempts to cancel execution of the task
java.util.concurrent.Future::isDone|Reports whether the task has finished, normally or otherwise
java.util.concurrent.Future::isCancelled|Reports whether the task was cancelled before it completed
java.util.concurrent.CompletableFuture::supplyAsync|Runs a value-producing task in the background and returns a future to collect its result later
java.util.concurrent.CompletableFuture::runAsync|Runs a task in the background that produces no result value
java.util.concurrent.CompletableFuture::completedFuture|Returns an already completed future holding the given value
java.util.concurrent.CompletableFuture::thenApply|Transforms the result with a function once this stage completes
java.util.concurrent.CompletableFuture::thenAccept|Passes the result to a consumer once this stage completes
java.util.concurrent.CompletableFuture::thenRun|Runs an action once this stage completes, ignoring its result
java.util.concurrent.CompletableFuture::thenCombine|Combines the results of two futures with a function when both complete
java.util.concurrent.CompletableFuture::thenCompose|Chains another future-producing stage onto this one, flattening the nested future
java.util.concurrent.CompletableFuture::exceptionally|Recovers from a failure by computing a fallback value from the exception
java.util.concurrent.CompletableFuture::whenComplete|Runs a callback with the result or the failure when this stage completes, without changing either
java.util.concurrent.CompletableFuture::handle|Computes a new value from the result or the failure, whichever this stage completed with
java.util.concurrent.CompletableFuture::allOf|Returns a future that completes when all the given futures complete
java.util.concurrent.CompletableFuture::anyOf|Returns a future that completes with the first of the given futures to finish
java.util.concurrent.CompletableFuture::join|Waits for completion and returns the result, wrapping failures in an unchecked exception
java.util.concurrent.CompletableFuture::complete|Completes the future with the given value if it has not already completed
java.util.concurrent.CompletableFuture::completeExceptionally|Completes the future with the given failure if it has not already completed
java.util.concurrent.CompletableFuture::orTimeout|Fails the future with a timeout exception if it does not complete within the given time
java.util.concurrent.CountDownLatch::await|Blocks the calling thread until the latch count reaches zero, as other threads signal they are finished
java.util.concurrent.CountDownLatch::countDown|Decrements the latch count, releasing waiting threads when it reaches zero
java.util.concurrent.CountDownLatch::getCount|Returns the current latch count
java.util.concurrent.CyclicBarrier::await|Waits until all parties have arrived at the barrier, then releases them together
java.util.concurrent.CyclicBarrier::reset|Resets the barrier to its initial state for another round of waiting
java.util.concurrent.Semaphore::acquire|Takes a permit, blocking until one is free, to limit how many threads enter a section at once
java.util.concurrent.Semaphore::release|Adds a permit back, possibly releasing a waiting thread
java.util.concurrent.Semaphore::tryAcquire|Takes a permit only if one is immediately available, without blocking
java.util.concurrent.Semaphore::availablePermits|Returns how many permits are currently free
java.util.concurrent.ConcurrentHashMap::putIfAbsent|Stores a mapping only if the key is not already present, atomically
java.util.concurrent.ConcurrentHashMap::computeIfAbsent|Computes and stores a value for a key only if it is absent, atomically
java.util.concurrent.ConcurrentHashMap::compute|Computes a new value for a key from its current value, atomically
java.util.concurrent.ConcurrentHashMap::merge|Merges a value into the map, combining with any existing value for the key
java.util.concurrent.ConcurrentHashMap::replace|Replaces the value for a key only if it is currently mapped as expected
java.util.concurrent.ConcurrentHashMap::remove|Removes a mapping, optionally only if it still holds the expected value
java.util.concurrent.BlockingQueue::put|Inserts an element, waiting if the queue is full until space becomes available
java.util.concurrent.BlockingQueue::take|Retrieves and removes the head element, waiting if the queue is empty
java.util.concurrent.BlockingQueue::offer|Inserts an element if space allows, optionally waiting up to a timeout
java.util.concurrent.BlockingQueue::poll|Retrieves and removes the head element, optionally waiting up to a timeout if empty
java.util.concurrent.BlockingQueue::drainTo|Moves all available elements from the queue into the given collection
java.util.concurrent.BlockingQueue::remainingCapacity|Returns how many more elements the queue can accept without blocking
java.util.concurrent.atomic.AtomicInteger::incrementAndGet|Atomically increments the shared counter by one and returns the new value
java.util.concurrent.atomic.AtomicInteger::getAndIncrement|Atomically increments the shared counter by one and returns the previous value
java.util.concurrent.atomic.AtomicInteger::decrementAndGet|Atomically decrements the shared counter by one and returns the new value
java.util.concurrent.atomic.AtomicInteger::addAndGet|Atomically adds a delta to the shared counter and returns the new value
java.util.concurrent.atomic.AtomicInteger::compareAndSet|Atomically sets the value only if it still equals the expected value
java.util.concurrent.atomic.AtomicInteger::get|Returns the current value of the atomic counter
java.util.concurrent.atomic.AtomicInteger::set|Sets the atomic counter to the given value
java.util.concurrent.atomic.AtomicLong::incrementAndGet|Atomically increments the shared long counter by one and returns the new value
java.util.concurrent.atomic.AtomicLong::addAndGet|Atomically adds a delta to the shared long counter and returns the new value
java.util.concurrent.atomic.AtomicLong::compareAndSet|Atomically sets the long value only if it still equals the expected value
java.util.concurrent.atomic.AtomicReference::compareAndSet|Atomically sets the reference only if it still points at the expected object
java.util.concurrent.atomic.AtomicReference::get|Returns the current reference
java.util.concurrent.atomic.AtomicReference::set|Sets the reference to the given object
java.util.concurrent.atomic.AtomicBoolean::compareAndSet|Atomically sets the flag only if it still holds the expected boolean
java.util.concurrent.atomic.AtomicBoolean::get|Returns the current boolean flag value
java.util.concurrent.atomic.AtomicBoolean::set|Sets the boolean flag to the given value
java.util.concurrent.TimeUnit::sleep|Sleeps the current thread for the given amount of this time unit
java.util.concurrent.TimeUnit::toMillis|Converts a duration in this unit into milliseconds
java.util.concurrent.TimeUnit::toSeconds|Converts a duration in this unit into seconds
java.util.concurrent.TimeUnit::convert|Converts a duration from another time unit into this one
java.math.BigDecimal::add|Adds two exact decimal amounts, like money, without binary floating point rounding
java.math.BigDecimal::subtract|Subtracts one exact decimal amount from another
java.math.BigDecimal::multiply|Multiplies two exact decimal amounts
java.math.BigDecimal::divide|Divides one exact decimal amount by another, with rounding if the quotient does not terminate
java.math.BigDecimal::remainder|Returns the remainder of dividing one exact decimal amount by another
java.math.BigDecimal::pow|Raises the exact decimal value to an integer power
java.math.BigDecimal::abs|Returns the absolute value of the exact decimal amount
java.math.BigDecimal::negate|Returns the exact decimal amount with its sign flipped
java.math.BigDecimal::signum|Reports whether the exact decimal value is negative, zero, or positive
java.math.BigDecimal::scale|Returns how many digits sit to the right of the decimal point
java.math.BigDecimal::setScale|Returns the value rounded or padded to the given number of decimal places
java.math.BigDecimal::stripTrailingZeros|Removes insignificant trailing zeros from the decimal representation
java.math.BigDecimal::compareTo|Compares two exact decimal amounts by numeric value, ignoring scale
java.math.BigDecimal::valueOf|Builds an exact decimal value from a long or a double through its text form
java.math.BigDecimal::toPlainString|Writes the decimal value without exponent notation
java.math.BigDecimal::intValueExact|Converts to an int, failing if any fractional part or overflow would be lost
java.math.BigDecimal::longValueExact|Converts to a long, failing if any fractional part or overflow would be lost
java.math.BigInteger::add|Adds two arbitrary-precision integers
java.math.BigInteger::subtract|Subtracts one arbitrary-precision integer from another
java.math.BigInteger::multiply|Multiplies two arbitrary-precision integers
java.math.BigInteger::divide|Divides one arbitrary-precision integer by another, truncating toward zero
java.math.BigInteger::remainder|Returns the remainder of dividing one arbitrary-precision integer by another
java.math.BigInteger::pow|Raises the arbitrary-precision integer to an integer power
java.math.BigInteger::gcd|Returns the greatest common divisor of two arbitrary-precision integers
java.math.BigInteger::mod|Returns the positive remainder of this integer modulo another
java.math.BigInteger::modPow|Raises to a power modulo another integer, as used in cryptography
java.math.BigInteger::modInverse|Returns the multiplicative inverse modulo another integer
java.math.BigInteger::probablePrime|Generates a random probable prime with the given bit length
java.math.BigInteger::isProbablePrime|Tests whether the integer is probably prime
java.math.BigInteger::bitLength|Returns how many bits the magnitude of the integer needs
java.math.BigInteger::bitCount|Counts the set bits in the two complement representation
java.math.BigInteger::toByteArray|Writes the integer as a big-endian two complement byte array
java.nio.file.Files::mismatch|Finds the first byte position where two files differ, or reports them identical
java.nio.file.Files::isSameFile|Reports whether two paths locate the same file
java.nio.file.Files::deleteIfExists|Deletes the file if it exists and reports whether anything was deleted
java.nio.file.Files::createTempDirectory|Creates a new empty temporary directory with a generated name
java.nio.file.Files::createSymbolicLink|Creates a symbolic link pointing at the given target
java.nio.file.Files::readSymbolicLink|Reads the target that a symbolic link points at
java.nio.file.Files::isSymbolicLink|Reports whether the path is a symbolic link
java.nio.file.Files::isHidden|Reports whether the file is considered hidden on this platform
java.nio.file.Files::isReadable|Reports whether the file exists and can be read
java.nio.file.Files::isWritable|Reports whether the file exists and can be written
java.nio.file.Files::isExecutable|Reports whether the file exists and can be executed
java.nio.file.Files::notExists|Reports whether the file definitely does not exist
java.nio.file.Files::probeContentType|Guesses the media type of a file from its name or contents
java.nio.file.Files::getLastModifiedTime|Returns when the file was last modified
java.nio.file.Files::setLastModifiedTime|Sets when the file was last modified
java.nio.file.Files::getOwner|Returns the owner of the file
java.nio.file.Files::newBufferedReader|Opens a buffered text reader over the file
java.nio.file.Files::newBufferedWriter|Opens a buffered text writer over the file, creating or truncating it
java.nio.file.Files::newInputStream|Opens an input stream reading bytes from the file
java.nio.file.Files::newOutputStream|Opens an output stream writing bytes to the file
java.nio.file.Files::newDirectoryStream|Opens a stream over the entries of a directory
java.nio.file.Files::find|Searches a directory tree for paths matching a predicate, with depth limit
java.nio.file.Files::lines|Streams the lines of a text file lazily
java.nio.file.Path::normalize|Cleans redundant dot and dot-dot elements out of a file path
java.nio.file.Path::relativize|Builds the relative path that leads from this path to another
java.nio.file.Path::resolveSibling|Resolves a sibling name against the parent directory of this path
java.nio.file.Path::isAbsolute|Reports whether the path is absolute rather than relative
java.nio.file.Path::getNameCount|Returns how many name elements the path has
java.nio.file.Path::getName|Returns the name element at the given index of the path
java.nio.file.Path::subpath|Extracts a slice of the path name elements between two indexes
java.nio.file.Path::startsWith|Reports whether the path begins with the given path elements
java.nio.file.Path::endsWith|Reports whether the path ends with the given path elements
java.nio.file.Path::toRealPath|Resolves the path to the real existing file, following links
java.nio.file.Path::toFile|Converts the path to the older file object form
java.nio.file.Path::toUri|Converts the path to a URI identifying the file
java.util.zip.CRC32::update|Feeds bytes into the running cyclic redundancy checksum
java.util.zip.CRC32::getValue|Returns the computed checksum value after feeding bytes
java.util.zip.CRC32::reset|Resets the checksum to its initial value for reuse
java.util.zip.Adler32::update|Feeds bytes into the running Adler checksum
java.util.zip.Adler32::getValue|Returns the computed Adler checksum value
java.util.zip.GZIPOutputStream::write|Writes bytes compressed in gzip format to the underlying stream
java.util.zip.GZIPOutputStream::finish|Finishes writing the compressed gzip data without closing the underlying stream
java.util.zip.GZIPInputStream::read|Reads decompressed bytes from a gzip stream
java.time.Duration::ofDays|Builds a duration of the given number of days
java.time.Duration::ofHours|Builds a duration of the given number of hours
java.time.Duration::ofSeconds|Builds a duration of the given number of seconds
java.time.Duration::ofMillis|Builds a duration of the given number of milliseconds
java.time.Duration::parse|Parses a duration from its ISO text form
java.time.Duration::plus|Adds another duration to this one
java.time.Duration::minus|Subtracts another duration from this one
java.time.Duration::multipliedBy|Scales the duration by a whole-number factor
java.time.Duration::dividedBy|Divides the duration by a whole-number factor
java.time.Duration::negated|Returns the duration with its sign flipped
java.time.Duration::abs|Returns the absolute value of the duration
java.time.Duration::isNegative|Reports whether the duration is negative
java.time.Duration::isZero|Reports whether the duration is exactly zero
java.time.Duration::toDays|Returns the whole number of days in the duration
java.time.Duration::toHours|Returns the whole number of hours in the duration
java.time.Duration::toMinutes|Returns the whole number of minutes in the duration
java.time.Duration::toSeconds|Returns the whole number of seconds in the duration
java.time.Duration::toMillis|Returns the whole number of milliseconds in the duration
java.time.Instant::ofEpochSecond|Builds an instant from seconds since the epoch
java.time.Instant::ofEpochMilli|Builds an instant from milliseconds since the epoch
java.time.Instant::parse|Parses an instant from its ISO text form
java.time.Instant::getEpochSecond|Returns the seconds since the epoch part of the instant
java.time.Instant::plusSeconds|Returns the instant shifted later by the given seconds
java.time.Instant::minusSeconds|Returns the instant shifted earlier by the given seconds
java.time.Instant::isAfter|Reports whether this instant is later than another
java.time.Instant::isBefore|Reports whether this instant is earlier than another
java.time.Instant::atZone|Views the instant as a date-time in the given time zone
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-java-std-pregloss57" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std-gloss57"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    glossed = set()
    for kind, title, stmt, aliases in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.setdefault(subj, (title, aliases))
        if kind == "purpose":
            glossed.add(subj)
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    dup = [s for s in PURPOSE if s in glossed]
    if dup:
        raise SystemExit(f"gloss subjects already glossed: {dup}")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
        for subj, gloss in PURPOSE.items():
            title, aliases = subjects[subj]
            f.write("\t".join(
                ("purpose", title, f"{subj} purpose: {gloss}.", aliases)) + "\n")
    print(f"base={len(rows)} gloss={len(PURPOSE)} total={len(rows)+len(PURPOSE)}")


if __name__ == "__main__":
    main()
