#!/usr/bin/env python3
"""coding-core-v1 atomizer (cycle 33, SPEC §12.33).

Self-authored deterministic fact set: language-independent common
core (algorithms, data structures, design patterns, generic error
causes, systems concepts). No external text is copied; every
statement below was written for this patch, so there is no
third-party license surface. Scope is deliberately small and
explicit: 148 topics (68 cycle-33 + 16 cycle-57 tranche 2 +
16 cycle-58 tranche 3: graph/string algorithms, sketches,
distributed-systems mechanisms + 16 cycle-59 tranche 4:
string/sort algorithms, OS memory, network transport, web
security and cryptography basics + 16 cycle-60 tranche 5:
data structures, search indexing, runtime and concurrency
mechanisms, encoding and symmetric cryptography + 16 cycle-61
tranche 6: structures, compression, key agreement, networking,
OS and hardware mechanisms).
This is a seed core, not a
textbook; coverage claims are limited to the topics listed here.

Output schema matches ts_atomize.py / rust_atomize.py:
kind<TAB>source<TAB>statement<TAB>aliases
Statements start with the subject so gold-subject matching in
coding_corpus_bench works unchanged. Aliases are alternative
names only (index surface), never symptom phrases.
"""
import hashlib
import json
import os
import sys

# subject -> (kind phrase, [(aspect, sentence)], [alias names])
TOPICS = {
    # --- algorithms / data structures ---
    "binary-search": ("a search algorithm for sorted arrays", [
        ("purpose", "finds a target value in a sorted array by repeatedly halving the search interval"),
        ("complexity", "runs in O(log n) time and O(1) extra space in the iterative form"),
        ("precondition", "requires the array to be sorted; on unsorted data the result is meaningless"),
        ("invariant", "keeps the target, if present, inside the current low..high interval"),
        ("pitfall", "midpoint computation (low + high) / 2 can overflow; low + (high - low) / 2 avoids it"),
    ], ["binary search", "bisect"]),
    "quicksort": ("a divide-and-conquer comparison sort", [
        ("purpose", "sorts by partitioning around a pivot and recursively sorting both sides"),
        ("complexity", "average O(n log n) time, worst case O(n^2) when pivots are consistently extreme"),
        ("stability", "is not a stable sort in its standard in-place form; equal elements may change order"),
        ("space", "uses O(log n) average stack space for the recursion"),
        ("pitfall", "already-sorted input with a first-element pivot degrades to quadratic time"),
    ], ["quick sort"]),
    "mergesort": ("a divide-and-conquer comparison sort", [
        ("purpose", "sorts by splitting the array in half, sorting each half, and merging the halves"),
        ("complexity", "runs in O(n log n) time in all cases"),
        ("stability", "is a stable sort when the merge step prefers the left half on ties"),
        ("space", "needs O(n) auxiliary space for merging arrays"),
        ("use", "suits linked lists and external sorting where sequential access dominates"),
    ], ["merge sort"]),
    "heapsort": ("a comparison sort based on a binary heap", [
        ("complexity", "runs in O(n log n) time in all cases with O(1) extra space"),
        ("stability", "is not a stable sort"),
        ("purpose", "repeatedly extracts the maximum from a heap built over the array"),
    ], ["heap sort"]),
    "breadth-first-search": ("a graph traversal algorithm", [
        ("purpose", "visits nodes level by level, closest to the start first, using a queue"),
        ("complexity", "runs in O(V + E) time on a graph with V vertices and E edges"),
        ("property", "finds shortest paths in unweighted graphs, measured in edges"),
        ("space", "can use O(V) memory for the frontier queue"),
    ], ["breadth first search", "bfs"]),
    "depth-first-search": ("a graph traversal algorithm", [
        ("purpose", "explores as deep as possible along each branch before backtracking, using a stack or recursion"),
        ("complexity", "runs in O(V + E) time on a graph with V vertices and E edges"),
        ("use", "underlies topological sorting, cycle detection, and connected-component labeling"),
        ("pitfall", "recursive form can overflow the call stack on very deep graphs"),
    ], ["depth first search", "dfs"]),
    "dijkstra": ("a shortest-path algorithm for weighted graphs", [
        ("purpose", "computes shortest paths from one source in a graph with non-negative edge weights"),
        ("mechanism", "repeatedly settles the unsettled node with the smallest tentative distance, using a priority queue"),
        ("complexity", "runs in O((V + E) log V) time with a binary heap"),
        ("constraint", "does not handle negative edge weights correctly; Bellman-Ford is needed there"),
        ("invariant", "once a node is settled, its distance is final"),
    ], ["dijkstra algorithm", "dijkstras algorithm", "Dijkstra"]),
    "a-star-search": ("a heuristic shortest-path algorithm", [
        ("purpose", "finds a shortest path while guiding expansion toward the goal with a heuristic estimate"),
        ("constraint", "the heuristic must never overestimate the true cost (admissible) to keep optimality"),
        ("relation", "with a zero heuristic it reduces to Dijkstra's algorithm"),
    ], ["a star", "astar"]),
    "dynamic-programming": ("an algorithm design technique", [
        ("purpose", "solves problems with overlapping subproblems by storing subproblem results instead of recomputing them"),
        ("forms", "comes in top-down memoization and bottom-up tabulation forms"),
        ("precondition", "needs optimal substructure: an optimal solution contains optimal sub-solutions"),
        ("effect", "turns exponential naive recursion, such as Fibonacci, into polynomial time"),
    ], ["dynamic programming", "memoization"]),
    "greedy-algorithm": ("an algorithm design technique", [
        ("purpose", "builds a solution by always taking the locally best choice"),
        ("constraint", "is only correct when the greedy-choice property and optimal substructure hold"),
        ("pitfall", "fails on coin systems and knapsack variants where a local optimum blocks the global one"),
    ], ["greedy"]),
    "two-pointers": ("an array scanning technique", [
        ("purpose", "moves two indices through a sequence to avoid nested loops, often on sorted data"),
        ("complexity", "typically reduces an O(n^2) pair search to O(n)"),
        ("use", "fits pair-sum, deduplication, and palindrome checks"),
    ], ["two pointers"]),
    "sliding-window": ("an array scanning technique", [
        ("purpose", "maintains a moving contiguous window and updates its aggregate incrementally"),
        ("complexity", "turns per-window recomputation into O(n) total work"),
        ("use", "fits longest-substring and maximum-subarray style problems"),
    ], ["sliding window"]),
    "union-find": ("a disjoint-set data structure", [
        ("purpose", "tracks a partition of elements into sets with union and find operations"),
        ("complexity", "with path compression and union by rank, operations are near-constant amortized"),
        ("use", "underlies Kruskal's minimum spanning tree and connectivity queries"),
    ], ["disjoint set", "union find"]),
    "hash-table": ("a key-value data structure", [
        ("purpose", "maps keys to values by hashing the key to a bucket index"),
        ("complexity", "average O(1) lookup and insert; worst case O(n) under many collisions"),
        ("collisions", "handles collisions by chaining entries in a bucket or by open addressing probing"),
        ("pitfall", "a poor hash function or adversarial keys can degrade it to linear scans"),
        ("resizing", "rehashes into a larger table when the load factor grows too high"),
    ], ["hash table", "hash map", "dictionary"]),
    "binary-search-tree": ("an ordered tree data structure", [
        ("invariant", "every node's left subtree holds smaller keys and its right subtree larger keys"),
        ("complexity", "lookup is O(log n) when balanced and O(n) when degenerate"),
        ("use", "supports ordered iteration and range queries that a hash table cannot"),
    ], ["bst", "binary search tree"]),
    "heap": ("a tree-based priority structure", [
        ("purpose", "keeps the minimum or maximum element accessible in O(1)"),
        ("complexity", "insert and extract-extreme cost O(log n); building from an array is O(n)"),
        ("use", "implements priority queues and the frontier in Dijkstra's algorithm"),
    ], ["priority queue", "binary heap"]),
    "trie": ("a prefix tree data structure", [
        ("purpose", "stores strings by shared prefixes so lookup cost depends on key length, not set size"),
        ("use", "fits autocomplete, spell checking, and IP routing tables"),
        ("pitfall", "can use much more memory than a hash set for sparse keys"),
    ], ["prefix tree"]),
    "linked-list": ("a node-based sequence structure", [
        ("complexity", "insertion and deletion at a known node are O(1); indexing is O(n)"),
        ("tradeoff", "gives up random access and cache locality compared with an array"),
        ("use", "fits queues and LRU caches where splicing dominates"),
    ], ["linked list"]),
    "stack": ("a last-in-first-out collection", [
        ("purpose", "pushes and pops elements at one end; the last pushed is the first popped"),
        ("use", "underlies function calls, undo history, and expression evaluation"),
        ("complexity", "push, pop, and peek are O(1)"),
    ], ["lifo"]),
    "queue": ("a first-in-first-out collection", [
        ("purpose", "enqueues at the back and dequeues from the front; first come, first served"),
        ("use", "underlies breadth-first search, task scheduling, and buffering"),
        ("complexity", "enqueue and dequeue are O(1) with a ring buffer or linked list"),
    ], ["fifo"]),
    "recursion": ("a problem-solving technique", [
        ("purpose", "solves a problem by calling the same function on smaller inputs until a base case"),
        ("pitfall", "a missing or unreachable base case recurses until the stack overflows"),
        ("tradeoff", "is not always slower than iteration; cost depends on call overhead and repeated subproblems"),
        ("relation", "every recursion can be rewritten as iteration with an explicit stack"),
    ], ["recursive function"]),
    "tail-recursion": ("a restricted form of recursion", [
        ("definition", "the recursive call is the very last operation, so no work remains after it returns"),
        ("effect", "a compiler with tail-call optimization can reuse the stack frame, giving O(1) stack space"),
        ("pitfall", "without tail-call optimization it still grows the stack like ordinary recursion"),
    ], ["tail recursion", "tail call"]),
    "backtracking": ("a search technique", [
        ("purpose", "explores a decision tree depth-first, undoing choices that cannot lead to a solution"),
        ("use", "fits constraint problems such as N-queens, Sudoku, and exact cover"),
        ("pitfall", "worst case is exponential; pruning decides practicality"),
    ], []),
    "topological-sort": ("an ordering algorithm for directed acyclic graphs", [
        ("purpose", "orders vertices so every edge points from earlier to later in the order"),
        ("constraint", "exists only for acyclic graphs; a cycle makes ordering impossible"),
        ("use", "schedules build steps and task dependencies"),
    ], ["topological sort", "toposort"]),
    "lru-cache": ("a bounded cache with least-recently-used eviction", [
        ("purpose", "evicts the entry that has gone unused the longest when capacity is reached"),
        ("mechanism", "combines a hash map with a doubly linked list for O(1) access and eviction"),
        ("pitfall", "a one-time full scan can flush useful entries out of the cache"),
    ], ["lru cache", "least recently used"]),
    "bloom-filter": ("a probabilistic set-membership structure", [
        ("purpose", "tests set membership in very little memory using several hash functions over a bit array"),
        ("property", "can return false positives but never false negatives"),
        ("constraint", "elements cannot be removed from the plain form"),
        ("use", "avoids expensive lookups for keys that are definitely absent"),
    ], ["bloom filter"]),
    "consistent-hashing": ("a distributed hashing scheme", [
        ("purpose", "maps keys and servers onto a ring so adding a server remaps only a small share of keys"),
        ("use", "balances load in distributed caches and sharded stores"),
        ("mechanism", "virtual nodes smooth out uneven key distribution"),
    ], ["consistent hashing"]),
    "big-o-notation": ("an asymptotic complexity notation", [
        ("purpose", "describes how resource use grows with input size, ignoring constant factors"),
        ("property", "O(n log n) eventually beats O(n^2) regardless of constants, for large enough n"),
        ("pitfall", "says nothing about small inputs, where constants and cache effects dominate"),
    ], ["big o", "time complexity"]),
    "amortized-analysis": ("a complexity analysis method", [
        ("purpose", "averages the cost of operations over a sequence, charging expensive steps to earlier cheap ones"),
        ("example", "dynamic-array append is amortized O(1) despite occasional O(n) copying on growth"),
    ], ["amortized"]),
    # --- design patterns ---
    "singleton-pattern": ("a creational design pattern", [
        ("purpose", "ensures a class has exactly one instance with a global access point"),
        ("pitfall", "acts as global state, which hides dependencies and complicates testing"),
        ("constraint", "lazy initialization must be synchronized in multithreaded code"),
    ], ["singleton"]),
    "factory-pattern": ("a creational design pattern", [
        ("purpose", "delegates object creation to a method or class so callers depend on an interface, not a concrete type"),
        ("use", "fits when the concrete type is decided by configuration or input at runtime"),
    ], ["factory method", "abstract factory"]),
    "observer-pattern": ("a behavioral design pattern", [
        ("purpose", "lets dependents subscribe to a subject and be notified automatically when its state changes"),
        ("use", "fits event systems and model-view synchronization without tight coupling"),
        ("pitfall", "forgotten unsubscription leaks observers and causes stale updates"),
        ("relation", "publish-subscribe adds a broker between publishers and subscribers"),
    ], ["observer", "pub sub", "publish subscribe"]),
    "strategy-pattern": ("a behavioral design pattern", [
        ("purpose", "encapsulates interchangeable algorithms behind one interface so they can be swapped at runtime"),
        ("use", "replaces conditional branches that select behavior with polymorphism or composition"),
    ], ["strategy"]),
    "adapter-pattern": ("a structural design pattern", [
        ("purpose", "wraps an incompatible interface so it matches the interface callers expect"),
        ("use", "integrates third-party or legacy code without modifying it"),
    ], ["adapter"]),
    "decorator-pattern": ("a structural design pattern", [
        ("purpose", "adds behavior to an object by wrapping it in another object with the same interface"),
        ("use", "composes optional features, such as buffering or logging, without subclass explosion"),
    ], ["decorator"]),
    "facade-pattern": ("a structural design pattern", [
        ("purpose", "provides one simple entry point over a complex subsystem"),
        ("use", "reduces coupling between callers and subsystem internals"),
    ], ["facade"]),
    "iterator-pattern": ("a behavioral design pattern", [
        ("purpose", "traverses a collection element by element without exposing its internal structure"),
        ("use", "underlies for-each loops and lazy sequence processing"),
    ], ["iterator"]),
    "command-pattern": ("a behavioral design pattern", [
        ("purpose", "encapsulates a request as an object so it can be queued, logged, undone, and redone"),
        ("use", "fits undo/redo stacks, macro recording, and job queues"),
        ("mechanism", "each command carries its own execute and undo operations"),
    ], ["command"]),
    "state-pattern": ("a behavioral design pattern", [
        ("purpose", "lets an object change behavior when its internal state changes, by delegating to state objects"),
        ("use", "replaces large state-dependent conditionals, such as order or connection lifecycles"),
    ], ["state machine"]),
    "dependency-injection": ("a design technique", [
        ("purpose", "supplies an object's dependencies from outside instead of having it construct them itself"),
        ("use", "makes components testable by substituting fakes for real dependencies"),
        ("relation", "is one form of inversion of control"),
    ], ["dependency injection", "inversion of control"]),
    "circuit-breaker": ("a resilience pattern", [
        ("purpose", "stops calling a failing dependency for a while after repeated failures, then probes recovery"),
        ("use", "prevents cascading failure and thread exhaustion when a downstream service is down"),
        ("states", "cycles through closed, open, and half-open states"),
    ], ["circuit breaker"]),
    "retry-with-backoff": ("a resilience technique", [
        ("purpose", "retries a failed operation after increasing delays, often with random jitter"),
        ("pitfall", "retrying non-idempotent operations can duplicate side effects such as payments"),
        ("pitfall", "synchronized retries from many clients create a thundering herd"),
    ], ["exponential backoff", "retry"]),
    "idempotency": ("a property of operations", [
        ("definition", "applying the operation multiple times has the same effect as applying it once"),
        ("use", "makes retries safe, for example a payment request carrying an idempotency key"),
        ("example", "setting a value to x is idempotent; incrementing a counter is not"),
    ], ["idempotent"]),
    # --- generic error causes ---
    "null-dereference": ("a runtime error cause", [
        ("cause", "code uses a reference that points to nothing, such as calling a method on null"),
        ("fix", "check for absence explicitly or model it with an optional type instead of null"),
    ], ["null pointer", "null reference"]),
    "index-out-of-bounds": ("a runtime error cause", [
        ("cause", "code accesses an array or list at an index outside its valid range"),
        ("fix", "validate indices against length, especially at loop boundaries"),
    ], ["out of bounds", "index error"]),
    "stack-overflow": ("a runtime error cause", [
        ("cause", "the call stack runs out of space, usually from unbounded or excessively deep recursion"),
        ("fix", "add a correct base case, convert to iteration, or make the recursion tail-recursive where supported"),
        ("symptom", "the program crashes after calling itself repeatedly without returning"),
    ], ["stack overflow"]),
    "memory-leak": ("a resource error cause", [
        ("cause", "memory that is no longer needed is never released, so usage grows without bound"),
        ("cause", "common sources are forgotten unsubscription, unbounded caches, and retained references"),
        ("fix", "bound caches, release handles deterministically, and profile retained objects"),
    ], ["memory leak"]),
    "race-condition": ("a concurrency error cause", [
        ("cause", "the result depends on the uncontrolled timing of concurrent operations"),
        ("example", "two threads read-modify-write a counter and one increment is lost"),
        ("fix", "protect shared state with locks or atomic operations, or avoid sharing it"),
    ], ["race condition", "data race"]),
    "deadlock": ("a concurrency error cause", [
        ("cause", "two or more threads each hold a lock the other needs and wait forever"),
        ("constraint", "needs at least two locks acquired in inconsistent order; one lock alone cannot deadlock this way"),
        ("fix", "acquire locks in a single global order, or use timeouts and try-lock"),
        ("conditions", "requires mutual exclusion, hold-and-wait, no preemption, and circular wait"),
    ], ["dead lock"]),
    "floating-point-rounding": ("a numeric representation effect", [
        ("cause", "binary floating point cannot represent most decimal fractions exactly, so 0.1 + 0.2 is not exactly 0.3"),
        ("fix", "use decimal arithmetic or integer minor units for money, and compare with a tolerance elsewhere"),
        ("property", "error grows with magnitude; large values have coarse spacing between representable numbers"),
    ], ["floating point", "rounding error"]),
    "integer-overflow": ("a numeric error cause", [
        ("cause", "an integer result exceeds the range of its fixed-width type and wraps or traps"),
        ("fix", "use a wider type or checked arithmetic at trust boundaries"),
    ], ["overflow"]),
    "off-by-one-error": ("a logic error cause", [
        ("cause", "a loop bound or index is wrong by exactly one, processing one element too many or too few"),
        ("fix", "test empty, single-element, and boundary inputs; prefer half-open intervals"),
    ], ["off by one"]),
    "n-plus-one-query": ("a database performance problem", [
        ("cause", "code runs one query for a list and then one extra query per row for related data"),
        ("fix", "fetch related data in one join or one batched query instead of per-row queries"),
        ("symptom", "page latency grows linearly with the number of rows displayed"),
    ], ["n plus one"]),
    "cache-invalidation": ("a caching problem", [
        ("cause", "cached data becomes stale when the underlying data changes"),
        ("fix", "use short lifetimes, versioned keys, or explicit invalidation on write"),
        ("pitfall", "invalidating too little serves stale data; too much destroys the cache benefit"),
    ], ["stale cache"]),
    "connection-pool-exhaustion": ("a resource error cause", [
        ("cause", "all pooled database connections are checked out and new requests wait or time out"),
        ("cause", "leaked connections that are never returned shrink the effective pool"),
        ("fix", "return connections deterministically and size the pool to downstream capacity"),
    ], ["connection pool"]),
    "encoding-mojibake": ("a text encoding error", [
        ("cause", "bytes written in one character encoding are decoded with another, garbling the text"),
        ("fix", "standardize on UTF-8 end to end and declare encodings explicitly"),
    ], ["mojibake", "character encoding"]),
    "timezone-dst-error": ("a time handling error cause", [
        ("cause", "local times are ambiguous or nonexistent around daylight-saving transitions"),
        ("fix", "store instants in UTC and convert to local time only for display"),
    ], ["daylight saving", "timezone"]),
    # --- systems concepts ---
    "acid": ("a set of transaction guarantees", [
        ("definition", "atomicity, consistency, isolation, and durability of database transactions"),
        ("atomicity", "a transaction either fully applies or not at all"),
        ("isolation", "concurrent transactions do not observe each other's partial work, to the level configured"),
        ("durability", "once committed, data survives crashes"),
    ], ["acid transaction", "ACID"]),
    "eventual-consistency": ("a consistency model", [
        ("definition", "replicas converge to the same value if writes stop, but a read may see stale data meanwhile"),
        ("constraint", "does not guarantee that a read sees the latest write"),
        ("use", "trades strict consistency for availability and latency in distributed stores"),
    ], ["eventual consistency"]),
    "cap-theorem": ("a distributed systems result", [
        ("definition", "during a network partition, a system must choose between consistency and availability"),
        ("pitfall", "it is not a free choice of any two of three at all times; the tradeoff binds under partition"),
    ], ["cap theorem"]),
    "database-index": ("a database access structure", [
        ("purpose", "speeds up lookups on indexed columns, typically with a B-tree"),
        ("tradeoff", "makes writes slower and uses extra storage, because every index must be maintained"),
        ("pitfall", "an index on a low-cardinality column may be ignored by the query planner"),
    ], ["database index", "b tree index"]),
    "mutex": ("a synchronization primitive", [
        ("purpose", "grants exclusive access to one thread at a time; the owner releases it"),
        ("difference", "a semaphore counts permits and can be released by another thread; a mutex has ownership"),
        ("pitfall", "forgetting to release it blocks all other threads indefinitely"),
    ], ["mutual exclusion", "lock"]),
    "semaphore": ("a synchronization primitive", [
        ("purpose", "limits concurrent access to a resource to a fixed number of permits"),
        ("difference", "unlike a mutex it has no owner; any thread can release a permit"),
    ], ["counting semaphore"]),
    "process-vs-thread": ("an operating system distinction", [
        ("definition", "a process has its own address space; threads of one process share memory"),
        ("tradeoff", "threads communicate cheaply but can corrupt each other's data; processes are isolated but heavier"),
    ], ["process", "thread"]),
    "utf-8": ("a character encoding", [
        ("definition", "encodes Unicode code points in one to four bytes, ASCII-compatible"),
        ("property", "is self-synchronizing: a reader can find character boundaries from any byte"),
        ("pitfall", "byte length, code point count, and displayed character count all differ"),
    ], ["utf 8", "unicode encoding"]),
    "hash-collision": ("a hashing phenomenon", [
        ("definition", "two different inputs produce the same hash value or bucket"),
        ("property", "collisions are unavoidable when inputs outnumber outputs, by the pigeonhole principle"),
        ("pitfall", "birthday bounds make collisions likely far sooner than intuition suggests"),
    ], ["hash collision"]),
    "immutability": ("a data design property", [
        ("definition", "a value cannot be changed after creation; updates produce new values"),
        ("use", "removes a class of race conditions and makes change tracking trivial"),
        ("tradeoff", "can allocate more unless the structure shares unchanged parts"),
    ], ["immutable"]),
    "pure-function": ("a function property", [
        ("definition", "the output depends only on the inputs and there are no side effects"),
        ("use", "pure functions are trivially testable, cacheable, and safe to run in parallel"),
    ], ["pure function"]),
    # --- cycle 57 tranche 2: graph algorithms, range structures,
    # --- data-systems mechanisms (SPEC §12.57) ---
    "bellman-ford": ("a shortest-path algorithm for weighted graphs", [
        ("purpose", "computes shortest paths from one source even when some edges have negative weights"),
        ("mechanism", "relaxes every edge repeatedly, V-1 rounds, so paths with more edges settle later"),
        ("complexity", "runs in O(V E) time, slower than Dijkstra on non-negative weights"),
        ("constraint", "a negative cycle reachable from the source makes shortest paths undefined; one extra round detects it"),
    ], ["bellman ford"]),
    "minimum-spanning-tree": ("a cheapest connecting structure of a weighted graph", [
        ("purpose", "connects all vertices with the smallest possible total edge weight and no cycles"),
        ("mechanism", "Kruskal grows it by adding cheapest edges that join different components; Prim grows it from one vertex"),
        ("property", "has exactly V-1 edges for V vertices when the graph is connected"),
        ("use", "fits cheapest network, cable, and clustering layouts"),
    ], ["mst", "minimum spanning tree"]),
    "segment-tree": ("a data structure for range queries over an array", [
        ("purpose", "answers range aggregate queries such as sum or minimum while supporting point updates, both fast"),
        ("complexity", "query and update each run in O(log n) time; storage is O(n)"),
        ("mechanism", "each node stores the aggregate of its interval; a query combines O(log n) disjoint intervals"),
        ("use", "suits range sum, range minimum, and range maximum with frequent updates"),
    ], ["segment tree"]),
    "fenwick-tree": ("a data structure for prefix sums over an array", [
        ("purpose", "maintains prefix sums with point updates, each in logarithmic time"),
        ("complexity", "update and prefix query each run in O(log n) time with O(n) storage"),
        ("mechanism", "each cell stores a partial sum over a power-of-two length block ending at its index"),
        ("tradeoff", "simpler and smaller than a segment tree, but only invertible aggregates like sum fit naturally"),
    ], ["binary indexed tree", "bit"]),
    "b-tree": ("a balanced search tree with wide nodes", [
        ("purpose", "keeps sorted keys searchable with very few disk reads by packing many keys per node"),
        ("property", "all leaves sit at the same depth, so search cost is uniform"),
        ("use", "underlies most database and filesystem indexes"),
        ("tradeoff", "wide nodes waste space for small in-memory sets compared with binary search trees"),
    ], ["b tree"]),
    "skip-list": ("a probabilistic layered linked list", [
        ("purpose", "gives ordered search, insert, and delete in expected logarithmic time without rebalancing"),
        ("mechanism", "upper layers skip over runs of elements like express lanes; node heights are chosen randomly"),
        ("tradeoff", "simpler to implement concurrently than balanced trees, at the cost of probabilistic guarantees"),
    ], ["skip list"]),
    "edit-distance": ("a string similarity measure", [
        ("definition", "the minimum number of insertions, deletions, and substitutions turning one string into another"),
        ("mechanism", "dynamic programming over prefixes of both strings fills a table of subproblem costs"),
        ("complexity", "runs in O(m n) time and space in the basic form for lengths m and n"),
        ("use", "fits spell checking, fuzzy matching, and diff-like comparisons"),
    ], ["levenshtein distance"]),
    "knapsack-problem": ("a combinatorial optimization problem", [
        ("definition", "choose items with weights and values to maximize value under a weight capacity"),
        ("mechanism", "dynamic programming over items and capacities stores the best value for each subproblem"),
        ("complexity", "the table form is pseudo-polynomial: O(n W) for n items and capacity W"),
        ("pitfall", "greedy by value density is optimal only for the fractional variant, not the 0/1 form"),
    ], ["knapsack"]),
    "rate-limiting": ("a traffic control mechanism", [
        ("purpose", "caps how many requests a client may make in a time window to protect a service"),
        ("mechanism", "common forms are fixed window counters, sliding windows, and token buckets that refill steadily"),
        ("tradeoff", "strict limits shed legitimate bursts; token buckets allow bursts up to bucket size"),
        ("pitfall", "per-instance counters multiply the effective limit when many servers share the traffic"),
    ], ["rate limit", "throttling"]),
    "optimistic-locking": ("a concurrency control technique", [
        ("purpose", "lets concurrent editors proceed without locks and fails the save that would overwrite a newer version"),
        ("mechanism", "each record carries a version; an update succeeds only if the version still matches the one read"),
        ("use", "fits low-contention editing where conflicts are rare"),
        ("tradeoff", "under high contention many updates fail and must retry, wasting work"),
    ], ["optimistic concurrency"]),
    "write-ahead-log": ("a durability mechanism in databases", [
        ("purpose", "survives crashes without losing committed changes by recording each change before applying it"),
        ("mechanism", "changes are appended sequentially to a log and forced to disk before the commit is acknowledged"),
        ("property", "recovery replays the log to redo committed work and undo incomplete work"),
        ("tradeoff", "every commit pays a sequential log write, though batching amortizes it"),
    ], ["wal", "write ahead log"]),
    "database-sharding": ("a horizontal scaling technique", [
        ("purpose", "splits rows across machines by a shard key when one server cannot hold or serve all the data"),
        ("mechanism", "a hash or range of the key decides which shard owns each row"),
        ("pitfall", "queries without the shard key scatter to every shard; joins across shards are expensive"),
        ("tradeoff", "rebalancing shards moves data and risks hot shards when keys are skewed"),
    ], ["sharding", "horizontal partitioning"]),
    "replication-lag": ("a delay in copied data becoming visible", [
        ("definition", "the time between a write on the primary and the same write appearing on a replica"),
        ("cause", "asynchronous replication applies changes after acknowledging the write, so copies trail behind"),
        ("pitfall", "reading your own write from a lagging replica can return stale data"),
        ("use", "read-your-writes consistency routes a user's reads to the primary or waits for the replica to catch up"),
    ], ["replica lag"]),
    "load-balancing": ("a traffic distribution mechanism", [
        ("purpose", "spreads requests across several servers so none is overloaded and failures are routed around"),
        ("mechanism", "policies include round robin, least connections, and hashing by client or key"),
        ("pitfall", "health checks that lag keep sending traffic to dead servers"),
        ("tradeoff", "sticky sessions keep state local but unbalance load when clients differ in activity"),
    ], ["load balancer"]),
    "message-queue": ("an asynchronous communication structure", [
        ("purpose", "decouples producers from consumers by buffering messages until a consumer processes them"),
        ("property", "absorbs bursts: producers keep working while consumers catch up at their own pace"),
        ("pitfall", "delivery is often at-least-once, so consumers must tolerate duplicates"),
        ("tradeoff", "adds operational moving parts and makes end-to-end ordering harder to reason about"),
    ], ["mq"]),
    "merkle-tree": ("a hash tree for verifying data integrity", [
        ("purpose", "verifies that a large data set is intact by comparing one root hash of chunk hashes"),
        ("mechanism", "leaves hash data chunks; each parent hashes its children, up to a single root"),
        ("property", "a proof for one chunk needs only O(log n) sibling hashes"),
        ("use", "fits file synchronization, blockchains, and tamper-evident logs"),
    ], ["hash tree"]),
    # --- cycle 58 tranche 3: graph/string algorithms, sketches,
    # --- distributed-systems mechanisms (SPEC §12.58) ---
    "floyd-warshall": ("an all-pairs shortest-path algorithm", [
        ("purpose", "computes the shortest distance between every pair of vertices in a weighted graph"),
        ("mechanism", "dynamic programming over allowed intermediate vertices, relaxing each pair through each vertex in turn"),
        ("complexity", "runs in O(V^3) time and O(V^2) space"),
        ("constraint", "handles negative edges but not negative cycles, which show up as negative diagonal entries"),
    ], ["floyd warshall"]),
    "strongly-connected-components": ("maximal mutually reachable groups in a directed graph", [
        ("definition", "groups of vertices where every vertex can reach every other vertex in the group"),
        ("mechanism", "Kosaraju runs depth-first search twice, the second pass on the reversed graph; Tarjan does it in one pass with lowlink values"),
        ("complexity", "runs in O(V + E) time"),
        ("use", "condensing each component to one node yields a directed acyclic graph for further analysis"),
    ], ["scc"]),
    "kmp-string-matching": ("a linear-time substring search algorithm", [
        ("purpose", "finds a pattern in a text without ever moving the text pointer backwards"),
        ("mechanism", "a prefix function records, for each pattern prefix, the longest proper prefix that is also a suffix, so mismatches resume instead of restarting"),
        ("complexity", "runs in O(n + m) time for text length n and pattern length m"),
        ("use", "fits streaming text where characters cannot be re-read"),
    ], ["knuth morris pratt", "kmp"]),
    "red-black-tree": ("a self-balancing binary search tree", [
        ("purpose", "keeps search, insert, and delete logarithmic by colouring nodes red or black under balance rules"),
        ("property", "no root-to-leaf path is more than twice as long as another, bounding the height"),
        ("mechanism", "insertion and deletion repair colour violations with rotations and recolouring"),
        ("use", "underlies many ordered map and set implementations"),
    ], ["red black tree"]),
    "count-min-sketch": ("a probabilistic frequency-estimation structure", [
        ("purpose", "estimates how often each item appeared in a stream using far less memory than exact counters"),
        ("mechanism", "several hash functions increment counters in a small table; the estimate is the minimum of the item's counters"),
        ("property", "estimates never undercount but may overcount when hashes collide"),
        ("use", "fits heavy-hitter detection in network and click streams"),
    ], ["count min sketch"]),
    "hyperloglog": ("a probabilistic distinct-count sketch", [
        ("purpose", "estimates how many distinct items a stream contained in a few kilobytes of memory"),
        ("mechanism", "hashes items and tracks the longest run of leading zeros seen in each of many registers, then combines them harmonically"),
        ("property", "relative error is a few percent with about a kilobyte of registers, independent of the count"),
        ("pitfall", "small cardinalities need a correction; the raw estimate is biased there"),
    ], ["hll"]),
    "reservoir-sampling": ("a streaming random-sampling method", [
        ("purpose", "keeps a uniform random sample of fixed size from a stream of unknown length"),
        ("mechanism", "the i-th item enters a reservoir of size k with probability k/i, evicting a random resident"),
        ("property", "after any prefix of the stream, every seen item is equally likely to be in the reservoir"),
        ("use", "fits sampling logs or events that cannot be stored or re-read"),
    ], ["reservoir sample"]),
    "event-sourcing": ("a state-storage pattern based on immutable events", [
        ("purpose", "stores every change as an immutable event record and rebuilds current state by replaying them"),
        ("property", "the full history is preserved, so past states and audit trails come for free"),
        ("mechanism", "snapshots cache replayed state so rebuilding does not replay from the beginning every time"),
        ("pitfall", "event schemas must evolve compatibly forever, since old events are never rewritten"),
    ], ["event sourcing"]),
    "vector-clock": ("a logical clock for distributed versions", [
        ("purpose", "tells whether one version of data happened before another or the two conflict"),
        ("mechanism", "each replica keeps a counter per replica; events increment the local entry and merges take element-wise maxima"),
        ("property", "version A precedes B exactly when every counter of A is at most the matching counter of B"),
        ("pitfall", "the clock grows with the number of replicas and needs pruning in large systems"),
    ], ["vector clock"]),
    "gossip-protocol": ("an epidemic information-spread mechanism", [
        ("purpose", "spreads membership and state updates through a cluster by random pairwise exchanges"),
        ("mechanism", "each node periodically picks a random peer and swaps what it knows"),
        ("property", "information reaches all nodes in logarithmic rounds with high probability, tolerating failures"),
        ("tradeoff", "convergence is eventual and probabilistic, not immediate or guaranteed per round"),
    ], ["gossip"]),
    "raft-consensus": ("a consensus algorithm for replicated logs", [
        ("purpose", "lets a cluster agree on one leader and one replicated log even when some machines crash"),
        ("mechanism", "a leader is elected for a term, appends entries to followers' logs, and commits once a majority holds them"),
        ("property", "a majority quorum means any two committed decisions overlap on at least one machine"),
        ("tradeoff", "availability needs a live majority; a minority partition cannot make progress"),
    ], ["raft"]),
    "two-phase-commit": ("an atomic commitment protocol across participants", [
        ("purpose", "makes a transaction across several participants commit everywhere or abort everywhere"),
        ("mechanism", "a coordinator first asks every participant to prepare and vote, then broadcasts commit or abort"),
        ("pitfall", "if the coordinator crashes after prepare, participants block holding locks until it recovers"),
        ("tradeoff", "strong atomicity at the cost of availability and latency"),
    ], ["2pc", "two phase commit"]),
    "saga-pattern": ("a long-transaction pattern built from local steps", [
        ("purpose", "coordinates a multi-service transaction as a sequence of local transactions without distributed locks"),
        ("mechanism", "each step has a compensating action that undoes it semantically if a later step fails"),
        ("tradeoff", "intermediate states are visible to others, unlike an atomic transaction"),
        ("pitfall", "compensations must be idempotent and can themselves fail, needing retries"),
    ], ["saga"]),
    "backpressure": ("a flow-control mechanism between producer and consumer", [
        ("purpose", "slows a fast producer when a consumer cannot keep up, instead of buffering without bound"),
        ("mechanism", "the consumer signals demand or capacity, and the producer sends only what was requested"),
        ("pitfall", "unbounded queues hide the mismatch until memory runs out"),
        ("use", "fits streaming pipelines, network sockets, and reactive streams"),
    ], ["back pressure"]),
    "tcp-three-way-handshake": ("the connection-opening exchange of TCP", [
        ("mechanism", "the client sends SYN, the server replies SYN-ACK, and the client answers ACK, synchronizing sequence numbers both ways"),
        ("purpose", "both sides agree on initial sequence numbers and confirm the other can receive before data flows"),
        ("pitfall", "the exchange costs one round trip before the first byte of data"),
        ("property", "half-open connections from spoofed SYNs can exhaust server state, which SYN cookies mitigate"),
    ], ["tcp handshake"]),
    "dns-resolution": ("the name-to-address lookup process", [
        ("purpose", "turns a hostname into IP addresses by querying a hierarchy of name servers"),
        ("mechanism", "a resolver asks root, then top-level-domain, then authoritative servers, caching each answer for its TTL"),
        ("pitfall", "stale cached answers keep traffic flowing to old addresses until the TTL expires"),
        ("property", "records such as A, AAAA, CNAME, and MX answer different questions about the same name"),
    ], ["dns lookup"]),
    # --- cycle-59 tranche 4: string/sort, OS, network, security ---
    "aho-corasick": ("a multi-pattern string matching algorithm", [
        ("purpose", "finds every occurrence of many keywords in one pass over a text, scanning the text once for all patterns at the same time"),
        ("mechanism", "builds a trie of the patterns with failure links, then follows transitions character by character like a finite automaton"),
        ("complexity", "runs in time linear in the text length plus the number of matches, after linear preprocessing in total pattern size"),
        ("use", "suits keyword filtering, intrusion detection signatures, and searching many dictionary words at once"),
    ], ["aho corasick"]),
    "suffix-array": ("a sorted index of all suffixes of a string", [
        ("purpose", "answers substring searches over one fixed large text by binary-searching the sorted list of all its suffixes"),
        ("property", "stores one integer offset per suffix, so it uses far less memory than a suffix tree"),
        ("complexity", "substring search takes O(m log n) comparisons for a pattern of length m in a text of length n"),
        ("use", "underlies genome indexing, compression, and longest-repeated-substring queries with the LCP array"),
    ], ["suffix array"]),
    "radix-sort": ("a non-comparison integer sort", [
        ("purpose", "sorts integers or fixed-length keys digit by digit, least significant digit first, using a stable counting sort per digit"),
        ("complexity", "runs in O(d (n + k)) time for d digits and digit range k, beating comparison sorts when d is small"),
        ("stability", "is stable when each digit pass is stable, which the least-significant-first order requires"),
        ("pitfall", "needs keys that decompose into digits; arbitrary comparison-only data cannot use it"),
    ], ["radix sort"]),
    "avl-tree": ("a self-balancing binary search tree", [
        ("purpose", "keeps a binary search tree height-balanced by rotating after insertions and deletions"),
        ("invariant", "at every node the heights of the two subtrees differ by at most one"),
        ("complexity", "search, insert, and delete all run in O(log n) worst-case time"),
        ("property", "is more strictly balanced than a red-black tree, so lookups are slightly faster and updates slightly costlier"),
    ], ["avl tree"]),
    "copy-on-write": ("a lazy page-sharing mechanism", [
        ("purpose", "lets parent and child share memory pages after a fork until one of them writes to a page, copying only then"),
        ("mechanism", "shared pages are marked read-only; a write faults, the kernel copies that one page, and the writer continues on its private copy"),
        ("use", "makes fork cheap and also underlies immutable snapshots and some string and container implementations"),
        ("pitfall", "the first write to each shared page pays a fault plus a copy, so write-heavy children lose the benefit"),
    ], ["cow"]),
    "virtual-memory": ("the per-process address-space abstraction", [
        ("purpose", "gives each process its own address space, mapped onto physical memory in pages by the kernel and hardware"),
        ("mechanism", "page tables translate virtual addresses; missing pages fault and are loaded, zeroed, or swapped in on demand"),
        ("property", "provides isolation between processes and lets total allocated memory exceed physical RAM"),
        ("pitfall", "when working sets exceed RAM, constant paging in and out (thrashing) collapses throughput"),
    ], ["paging"]),
    "tcp-congestion-control": ("the sender-side rate adaptation of TCP", [
        ("purpose", "keeps a sender from flooding a network path by slowing down when packets are lost and probing for more bandwidth when they are not"),
        ("mechanism", "a congestion window limits unacknowledged data; it grows during slow start and congestion avoidance and shrinks on loss signals"),
        ("property", "loss, delay, or explicit congestion marks are the feedback signals different variants react to"),
        ("pitfall", "bufferbloat: oversized queues hide loss signals, so latency explodes before the sender backs off"),
    ], ["congestion control"]),
    "tls-handshake": ("the connection setup of Transport Layer Security", [
        ("purpose", "lets a browser and server agree on encryption keys and verify the server identity before HTTP runs over the encrypted connection"),
        ("mechanism", "the server presents a certificate chain; both sides derive session keys from an ephemeral key exchange and switch to symmetric encryption"),
        ("property", "forward secrecy means later theft of the server key does not decrypt recorded sessions"),
        ("pitfall", "skipping certificate verification silently removes the authentication the handshake exists to provide"),
    ], ["tls"]),
    "http-caching": ("reuse of stored HTTP responses", [
        ("purpose", "lets browsers and proxies answer repeat requests from a stored response instead of fetching it again"),
        ("mechanism", "Cache-Control headers set freshness lifetimes; validators such as ETag let a cache revalidate cheaply with a 304 response"),
        ("pitfall", "caching a personalized or authenticated response in a shared cache leaks it to other users"),
        ("property", "immutable, fingerprinted asset URLs can be cached for a year because the URL changes with the content"),
    ], ["cache-control"]),
    "csrf": ("a cross-site request forgery attack", [
        ("purpose", "a malicious site makes a logged-in browser submit a form to another site, riding the victim's cookies without the victim clicking there"),
        ("defense", "unpredictable per-session tokens in forms, plus SameSite cookies, stop forged requests from being accepted"),
        ("property", "the attacker cannot read the response cross-origin, so the attack only triggers state-changing requests blindly"),
        ("pitfall", "state-changing GET endpoints are forgeable with a plain image tag"),
    ], ["cross-site request forgery"]),
    "sql-injection": ("a query-structure injection vulnerability", [
        ("purpose", "user input pasted into a database query string lets an attacker change what the query does, reading or destroying data"),
        ("defense", "parameterized queries with bound placeholders keep input as data, never as query structure"),
        ("pitfall", "escaping quotes by hand misses encodings and contexts; string-built queries stay fragile"),
        ("property", "second-order injection stores the payload first and triggers it in a later query"),
    ], ["sqli"]),
    "cross-site-scripting": ("a script injection vulnerability in web pages", [
        ("purpose", "attacker-supplied text is rendered as HTML or script in another user's browser, running with that site's privileges"),
        ("defense", "context-aware output encoding, treating user text as data rather than markup, prevents it"),
        ("property", "stored XSS persists in the database and fires for every viewer; reflected XSS rides in the request itself"),
        ("pitfall", "a Content-Security-Policy is a safety net, not a substitute for encoding"),
    ], ["xss"]),
    "password-hashing": ("one-way storage of password verifiers", [
        ("purpose", "stores user passwords so a leaked database does not reveal them and brute force stays expensive"),
        ("mechanism", "a slow, salted, memory-hard hash such as Argon2 or bcrypt is stored instead of the password; login rehashes and compares"),
        ("property", "a unique random salt per password defeats precomputed rainbow tables and hides password reuse"),
        ("pitfall", "fast general hashes like SHA-256 let attackers test billions of guesses per second"),
    ], ["argon2", "bcrypt"]),
    "public-key-cryptography": ("asymmetric key-pair cryptography", [
        ("purpose", "uses a public key anyone may know and a private key only the owner holds, enabling encryption and signatures without a shared secret"),
        ("mechanism", "encrypting to the public key can only be undone with the private key; signing with the private key verifies with the public key"),
        ("property", "much slower than symmetric encryption, so protocols use it to agree on a symmetric session key"),
        ("pitfall", "without authenticating whose public key it is, a man in the middle substitutes their own"),
    ], ["asymmetric cryptography"]),
    "digital-signature": ("a cryptographic proof of origin and integrity", [
        ("purpose", "proves a message came from the holder of a private key and was not altered afterwards"),
        ("mechanism", "the signer hashes the message and signs the hash with the private key; anyone verifies with the public key"),
        ("property", "provides non-repudiation that a shared-secret MAC cannot, because only one party could have signed"),
        ("pitfall", "signing attacker-chosen data with the same key used elsewhere can be repurposed across protocols"),
    ], ["signing"]),
    "oauth2": ("a delegated authorization framework", [
        ("purpose", "lets a user grant an application limited access to their account on another service without sharing their password"),
        ("mechanism", "the application redirects the user to the provider, receives an authorization code, and exchanges it for a scoped access token"),
        ("property", "tokens carry scopes and expiry, so access is narrower and revocable compared with a password"),
        ("pitfall", "OAuth2 is authorization, not authentication; treating an access token as proof of identity is a classic bug"),
    ], ["oauth"]),
    # --- cycle-60 tranche 5: structures, indexing, runtime ---
    "circular-buffer": ("a fixed-size ring data structure", [
        ("purpose", "keeps the most recent samples in a fixed-size buffer where new values overwrite the oldest ones in place"),
        ("mechanism", "head and tail indices advance modulo the capacity, wrapping around the underlying array"),
        ("property", "push and pop are O(1) with no allocation after creation, suiting audio and sensor streams"),
        ("pitfall", "when full, overwriting silently discards unread data unless the producer checks occupancy first"),
    ], ["ring buffer"]),
    "cuckoo-hashing": ("an open-addressing hash table scheme", [
        ("purpose", "stores each key in one of two candidate slots given by two hash functions, keeping lookup to at most two probes"),
        ("mechanism", "inserting into an occupied slot evicts the resident key to its alternate slot, possibly cascading"),
        ("property", "worst-case O(1) lookup, at the cost of occasional rehashing when eviction cycles form"),
        ("pitfall", "high load factors make insertion loops likely; practical tables keep load below about half"),
    ], []),
    "b-plus-tree": ("a balanced tree index structure", [
        ("purpose", "indexes records so point lookups and range scans are both fast, as in database indexes"),
        ("mechanism", "internal nodes hold only separator keys for routing; all records live in leaf nodes linked in key order"),
        ("property", "the leaf chain makes range scans a sequential walk instead of repeated tree descents"),
        ("pitfall", "updates must maintain separators and leaf links; a stale separator silently misroutes searches"),
    ], ["b+ tree"]),
    "log-structured-merge-tree": ("a write-optimized storage structure", [
        ("purpose", "absorbs heavy write loads by buffering updates in memory and flushing them as sorted immutable runs"),
        ("mechanism", "writes go to a memtable and a write-ahead log; background compaction merges runs and drops overwritten versions"),
        ("property", "writes are mostly sequential, but reads may check several runs and deleted keys linger until compaction"),
        ("pitfall", "compaction debt under sustained writes causes space and latency blowups if it falls behind"),
    ], ["lsm tree", "lsmtree"]),
    "inverted-index": ("a term-to-documents index structure", [
        ("purpose", "answers which documents contain a word without scanning every document, the core of text search"),
        ("mechanism", "each term maps to a posting list of document ids, often with positions and frequencies"),
        ("property", "multi-term queries intersect or merge posting lists instead of reading document bodies"),
        ("pitfall", "very common terms have huge posting lists and carry little signal, so they are downweighted or dropped"),
    ], []),
    "tf-idf": ("a term weighting scheme for search ranking", [
        ("purpose", "scores how important a word is to a document relative to the whole collection"),
        ("mechanism", "term frequency in the document is multiplied by inverse document frequency across the collection"),
        ("property", "rare terms that appear often in one document score high; words appearing everywhere score near zero"),
        ("pitfall", "it is a bag-of-words score with no notion of word order, synonyms, or meaning"),
    ], ["term frequency inverse document frequency"]),
    "pagerank": ("a link-based importance ranking algorithm", [
        ("purpose", "turns links between web pages into an importance score for each page, where a link from an important page counts more"),
        ("mechanism", "iteratively, each page distributes its score equally over its outgoing links, with a damping factor for random jumps"),
        ("property", "converges to the stationary distribution of a random surfer following links"),
        ("pitfall", "link farms and dangling pages with no outgoing links distort scores unless handled explicitly"),
    ], []),
    "kruskal-algorithm": ("a minimum spanning tree algorithm", [
        ("purpose", "builds the cheapest set of edges connecting all vertices of a weighted graph without cycles"),
        ("mechanism", "edges are considered in increasing weight order and added when they join two different components, tracked by union-find"),
        ("property", "runs in O(E log E) dominated by sorting the edges"),
        ("pitfall", "on a disconnected graph it yields a forest, not a tree, which callers often forget to check"),
    ], ["kruskal"]),
    "counting-sort": ("a non-comparison integer sort", [
        ("purpose", "sorts integer keys by counting how often each value occurs instead of comparing elements"),
        ("mechanism", "a histogram over the value range is prefix-summed into output positions, then elements are placed stably"),
        ("property", "runs in O(n + k) time for range k, beating comparison sorts when the range is small"),
        ("pitfall", "a huge value range makes the histogram infeasible even for few elements"),
    ], []),
    "insertion-sort": ("a simple comparison sort", [
        ("purpose", "sorts by growing a sorted prefix and inserting each next element into its place"),
        ("mechanism", "each element shifts larger predecessors right until its slot is found"),
        ("property", "O(n^2) worst case but O(n) on nearly sorted input and stable, so it is used for small runs inside larger sorts"),
        ("pitfall", "quadratic shifting makes it unusable beyond a few dozen unsorted elements"),
    ], []),
    "garbage-collection": ("automatic memory reclamation in a runtime", [
        ("purpose", "reclaims memory of objects that are no longer reachable, without the programmer freeing them"),
        ("mechanism", "the collector traces reachability from roots such as stack and globals, then frees or compacts the rest"),
        ("property", "prevents use-after-free and double-free at the cost of collector pauses and tuning complexity"),
        ("pitfall", "objects still referenced by forgotten caches or listeners are never collected, so leaks remain possible"),
    ], ["gc"]),
    "just-in-time-compilation": ("runtime compilation of hot code", [
        ("purpose", "compiles frequently executed bytecode or interpreted code to native machine code while the program runs"),
        ("mechanism", "a profiler finds hot methods; the compiler optimizes them using observed types and branch behavior"),
        ("property", "speculative optimizations such as inlining guarded by checks can beat ahead-of-time code, with deoptimization as fallback"),
        ("pitfall", "warmup time and unpredictable pauses make latency-sensitive cold starts suffer"),
    ], ["jit compilation", "jit"]),
    "thread-pool": ("a bounded set of reusable worker threads", [
        ("purpose", "runs many short background tasks on a bounded set of reusable worker threads instead of starting a new thread per task"),
        ("mechanism", "tasks are queued and workers pull the next task when free; pool size and queue bounds cap concurrency"),
        ("property", "amortizes thread creation cost and protects downstream resources from unbounded parallelism"),
        ("pitfall", "tasks that block waiting on other queued tasks can deadlock a fixed-size pool"),
    ], []),
    "actor-model": ("a message-passing concurrency model", [
        ("purpose", "structures concurrency as isolated actors that communicate only by asynchronous messages, avoiding shared mutable state"),
        ("mechanism", "each actor processes its mailbox one message at a time, so its internal state needs no locks"),
        ("property", "failure isolation and location transparency make it suit distributed and fault-tolerant systems"),
        ("pitfall", "unbounded mailboxes hide overload until memory runs out; backpressure must be designed in"),
    ], []),
    "symmetric-encryption": ("shared-secret key cryptography", [
        ("purpose", "encrypts and decrypts data with the same secret key, as in AES"),
        ("mechanism", "a block or stream cipher transforms plaintext under the key; the identical key reverses it"),
        ("property", "fast enough for bulk data, but both parties must share and protect the key, and it alone gives no sender authentication"),
        ("pitfall", "reusing a nonce or IV with the same key in modes such as GCM or CTR destroys confidentiality"),
    ], ["shared secret encryption"]),
    "base64-encoding": ("a binary-to-text encoding", [
        ("purpose", "represents arbitrary binary bytes as printable ASCII text, for example inside JSON or email"),
        ("mechanism", "every three bytes become four characters from a 64-symbol alphabet, with padding to a multiple of four"),
        ("property", "expands data by about a third and is an encoding, not encryption; anyone can decode it"),
        ("pitfall", "the standard alphabet contains plus and slash, which need the URL-safe variant in URLs and filenames"),
    ], ["base64"]),
    # --- cycle-61 tranche 6: structures, compression, crypto,
    # networking, OS and hardware mechanisms ---
    "priority-queue": ("a queue ordered by priority rather than arrival", [
        ("purpose", "always returns the highest priority item first, regardless of insertion order"),
        ("mechanism", "usually a binary heap where insertion and removal of the extreme element cost O(log n)"),
        ("property", "ties between equal priorities have no guaranteed order unless a sequence number is added"),
        ("pitfall", "changing an item's priority in place needs a decrease-key operation many implementations lack"),
    ], []),
    "deque": ("a double-ended queue data structure", [
        ("purpose", "supports pushing and popping at both the front and the back in O(1)"),
        ("mechanism", "implemented as a ring buffer or linked blocks so neither end shifts the whole contents"),
        ("property", "generalizes both stack and queue; a sliding-window maximum uses it to keep candidates in order"),
        ("pitfall", "random access by index may be slower than a plain array depending on the implementation"),
    ], ["double-ended queue"]),
    "quickselect": ("a selection algorithm related to quicksort", [
        ("purpose", "finds the k-th smallest element without fully sorting the array"),
        ("mechanism", "partitions around a pivot like quicksort but recurses only into the side containing k"),
        ("property", "average O(n) time, though a bad pivot sequence degrades it to O(n^2)"),
        ("pitfall", "it rearranges the input in place, so copy first if the original order matters"),
    ], []),
    "huffman-coding": ("a lossless prefix-code compression scheme", [
        ("purpose", "assigns shorter bit codes to symbols that occur more often, shrinking the encoded data"),
        ("mechanism", "repeatedly merges the two least frequent symbols into a tree; paths from the root are the codes"),
        ("property", "no code is a prefix of another, so the bit stream decodes unambiguously without separators"),
        ("pitfall", "the code table itself must be stored or rebuilt, which eats the gain on small inputs"),
    ], ["huffman code"]),
    "run-length-encoding": ("a simple lossless compression scheme", [
        ("purpose", "replaces runs of a repeated value with one copy plus a count of repetitions"),
        ("mechanism", "scans the input and emits a value and run length whenever the value changes"),
        ("property", "works well on data with long repeats such as simple images and sparse bitmaps"),
        ("pitfall", "on data without repeats it expands the output instead of compressing it"),
    ], ["rle"]),
    "diffie-hellman": ("a key-agreement protocol", [
        ("purpose", "lets two parties agree on a shared secret over a public channel without sending the secret itself"),
        ("mechanism", "each side publishes a public value derived from a private exponent; both combine them into the same secret"),
        ("property", "security rests on the discrete logarithm problem being hard to reverse"),
        ("pitfall", "unauthenticated exchange is open to a man-in-the-middle, so it is paired with signatures or certificates"),
    ], ["diffie-hellman key exchange"]),
    "hmac": ("a keyed message authentication code", [
        ("purpose", "proves a message came from a holder of the secret key and was not altered"),
        ("mechanism", "hashes the message together with the key in a nested two-pass construction over a hash function"),
        ("property", "unlike a plain hash, an attacker without the key cannot forge a valid tag"),
        ("pitfall", "comparing tags with early-exit equality leaks timing; use a constant-time comparison"),
    ], ["hash-based message authentication code"]),
    "websocket": ("a full-duplex web communication protocol", [
        ("purpose", "keeps a connection open so the server can push messages at any time, not only in reply to requests"),
        ("mechanism", "starts as an HTTP request that upgrades the connection, then exchanges framed messages both ways"),
        ("property", "lower overhead than polling, with small frame headers after the handshake"),
        ("pitfall", "connections are stateful, so load balancers and proxies must handle long-lived sockets"),
    ], ["web socket"]),
    "remote-procedure-call": ("a distributed communication abstraction", [
        ("purpose", "lets a program call a function that executes on another machine as if it were local"),
        ("mechanism", "a stub serializes the arguments, sends them over the network, and unmarshals the reply"),
        ("property", "hides transport details but not latency, partial failure, or version skew between sides"),
        ("pitfall", "a timeout does not say whether the call ran, so retries need idempotency"),
    ], ["rpc"]),
    "container": ("an operating-system-level isolation unit", [
        ("purpose", "packages an application with its dependencies and runs it isolated from other workloads on one host"),
        ("mechanism", "namespaces give private views of processes, network, and filesystem while cgroups limit CPU and memory"),
        ("property", "shares the host kernel, so it starts faster and uses less memory than a virtual machine"),
        ("pitfall", "isolation is weaker than a hypervisor's; a kernel exploit can escape to the host"),
    ], ["os container"]),
    "hypervisor": ("software that runs virtual machines", [
        ("purpose", "lets several guest operating systems share one physical machine as separate virtual machines"),
        ("mechanism", "traps privileged guest operations and emulates or passes through hardware devices"),
        ("property", "each guest has its own kernel, giving stronger isolation than containers at higher overhead"),
        ("pitfall", "device emulation is a large attack surface; passthrough reduces it but complicates migration"),
    ], ["virtual machine monitor", "vmm"]),
    "memory-paging": ("a virtual memory management scheme", [
        ("purpose", "gives each process its own virtual address space mapped onto physical memory"),
        ("mechanism", "the address space is split into fixed-size pages that a page table maps to physical frames"),
        ("property", "pages can be swapped to disk, shared between processes, or marked read-only for protection"),
        ("pitfall", "touching a non-resident page faults into the kernel, and thrashing collapses performance"),
    ], ["paging", "virtual memory paging"]),
    "file-descriptor": ("a small integer handle for an open resource", [
        ("purpose", "refers to an open file, socket, or pipe within a process in Unix-like systems"),
        ("mechanism", "indexes a per-process table whose entries point at kernel objects with a file position and flags"),
        ("property", "the same descriptor API works uniformly for files, sockets, pipes, and devices"),
        ("pitfall", "descriptors are a finite per-process resource; leaking them eventually fails opens with EMFILE"),
    ], ["fd"]),
    "system-call": ("the controlled entry point into the kernel", [
        ("purpose", "lets a user program request kernel services such as file I/O, process creation, or memory mapping"),
        ("mechanism", "a trap instruction switches the CPU to privileged mode with a call number and arguments in registers"),
        ("property", "the boundary lets the kernel validate pointers and permissions before acting"),
        ("pitfall", "each call has fixed overhead, so batching many small operations is much faster"),
    ], ["syscall"]),
    "context-switch": ("the CPU handover between threads", [
        ("purpose", "stops running one thread and resumes another so many threads share one core"),
        ("mechanism", "saves registers and stack state of the outgoing thread and restores those of the incoming one"),
        ("property", "enables preemptive multitasking but costs cache warmth as well as the switch itself"),
        ("pitfall", "excessive switching from lock contention or tiny time slices wastes most of the CPU"),
    ], []),
    "cpu-cache": ("fast on-chip memory between CPU and RAM", [
        ("purpose", "makes recently used memory much faster to access again than going to main memory"),
        ("mechanism", "stores copies of memory in cache lines across levels, exploiting temporal and spatial locality"),
        ("property", "sequential access prefetches well, while pointer-chasing over scattered objects misses constantly"),
        ("pitfall", "two cores writing different variables in one cache line cause false sharing and slow both down"),
    ], ["cache memory"]),
}


def main() -> int:
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "out-coding-core"
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for subject, (kind, aspects, aliases) in TOPICS.items():
        # Deterministic alias rule (cycle 33): the spaced form of
        # a hyphenated subject is always an alias name, plus the
        # curated alternative names. No symptom phrases.
        names = list(aliases)
        spaced = subject.replace("-", " ")
        if spaced != subject and spaced not in names:
            names.append(spaced)
        alias_field = ";".join(f"{subject}={a}" for a in names)
        rows.append(("kind", "coding-core-v1", f"{subject} is {kind}.", alias_field))
        for aspect, sentence in aspects:
            rows.append((aspect, "coding-core-v1",
                         f"{subject} {aspect}: {sentence}.", alias_field))
    facts_path = os.path.join(out_dir, "facts.tsv")
    with open(facts_path, "w", encoding="utf-8") as fh:
        for kind, source, statement, alias_field in rows:
            assert "\t" not in statement and "\n" not in statement
            fh.write(f"{kind}\t{source}\t{statement}\t{alias_field}\n")
    digest = hashlib.sha256(open(facts_path, "rb").read()).hexdigest()
    manifest = {
        "patch": "coding-core-v1",
        "topics": len(TOPICS),
        "facts": len(rows),
        "source": "self-authored deterministic fact set; no external text",
        "license": "own work, no third-party license surface",
        "scope": "algorithms, data structures, design patterns, "
                 "generic error causes, systems concepts; seed core",
        "facts_sha256": digest,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    print(f"coding-core-v1: {len(TOPICS)} topics, {len(rows)} facts -> {facts_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
