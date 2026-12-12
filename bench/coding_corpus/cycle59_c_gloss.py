#!/usr/bin/env python3
"""Cycle 59 C long-tail purpose gloss (SPEC 12.59).

Self-authored gloss, same rule as cycles 46-49/57/58: written
from general C/POSIX library knowledge, no external text copied
or consulted. Scope is explicit and bounded -- the tranche
cycle 46 left out (377 glossed subjects): pthread core
(create/join/detach, mutex, condition variable, rwlock, once,
thread-specific keys, spinlock, barrier, cancellation, cleanup,
attributes basics), sockets (sys/socket core plus netdb and
arpa/inet address conversion), memory mapping (sys/mman),
readiness (poll, epoll, eventfd, timerfd, inotify), POSIX
semaphores and message queues, async I/O (aio), dynamic
loading (dlfcn), signal remainder (sigwait family, sigqueue,
alt stack), process spawn basics, scatter-gather and zero-copy
I/O (sys/uio, sendfile, splice family in fcntl), and the
regex/search/glob/fnmatch/iconv utilities. The rest of the
roughly 8,480 unglossed subjects (elf constants, math/complex/
tgmath variants, wchar remainder, termios, sched CPU sets,
...) are out of scope this cycle; coverage claims are limited
to the names in PURPOSE below.

Transform: read out-c-musl-pregloss59/facts.tsv (the adopted
cycle-56 form, preserved byte-identically), append one
`purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle59_c_gloss.py [src_facts] [out_dir]
Defaults: out-c-musl-pregloss59/facts.tsv -> out-c-musl-gloss59/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
pthread::pthread_create|Starts a new thread running a given function with a given argument
pthread::pthread_join|Waits for a thread to finish and collects the value it returned
pthread::pthread_detach|Marks a thread so its resources are freed automatically when it ends, without joining
pthread::pthread_exit|Ends the calling thread, handing a return value to whoever joins it
pthread::pthread_self|Returns the identifier of the calling thread
pthread::pthread_equal|Reports whether two thread identifiers name the same thread
pthread::pthread_cancel|Sends a cancellation request to a thread
pthread::pthread_testcancel|Creates a cancellation point where a pending cancellation request takes effect
pthread::pthread_setcancelstate|Enables or disables delivery of cancellation requests to the calling thread
pthread::pthread_setcanceltype|Chooses whether cancellation acts immediately or only at cancellation points
pthread::pthread_cleanup_push|Registers a handler to run if the thread is cancelled or exits through the matching pop
pthread::pthread_cleanup_pop|Removes the innermost cleanup handler, optionally running it now
pthread::pthread_once|Runs an initialization routine exactly once across all threads
pthread::pthread_key_create|Creates a key for data that each thread keeps its own copy of
pthread::pthread_key_delete|Deletes a thread-specific data key
pthread::pthread_getspecific|Reads the calling thread's own value stored under a key
pthread::pthread_setspecific|Stores a value that only the calling thread sees under a key
pthread::pthread_mutex_init|Initializes a mutex, optionally with chosen attributes
pthread::pthread_mutex_destroy|Destroys a mutex that is no longer used
pthread::pthread_mutex_lock|Locks a mutex, waiting until the current owner unlocks it
pthread::pthread_mutex_trylock|Locks a mutex only if it is free right now, without waiting
pthread::pthread_mutex_timedlock|Locks a mutex, giving up if it stays busy past a deadline
pthread::pthread_mutex_unlock|Unlocks a mutex held by the calling thread
pthread::pthread_mutex_consistent|Marks a robust mutex usable again after its owner died holding it
pthread::pthread_cond_init|Initializes a condition variable threads can sleep on
pthread::pthread_cond_destroy|Destroys a condition variable that is no longer used
pthread::pthread_cond_wait|Sleeps until another thread signals that a shared condition may now hold, releasing the mutex while asleep
pthread::pthread_cond_timedwait|Sleeps on a condition variable but wakes by a deadline even without a signal
pthread::pthread_cond_signal|Wakes one thread sleeping on a condition variable
pthread::pthread_cond_broadcast|Wakes every thread sleeping on a condition variable
pthread::pthread_rwlock_init|Initializes a read-write lock that many readers or one writer can hold
pthread::pthread_rwlock_destroy|Destroys a read-write lock that is no longer used
pthread::pthread_rwlock_rdlock|Takes a read-write lock for reading, sharing it with other readers
pthread::pthread_rwlock_wrlock|Takes a read-write lock for writing, excluding all readers and writers
pthread::pthread_rwlock_tryrdlock|Takes a read lock only if it is available right now, without waiting
pthread::pthread_rwlock_trywrlock|Takes a write lock only if it is available right now, without waiting
pthread::pthread_rwlock_timedrdlock|Takes a read lock, giving up if it stays unavailable past a deadline
pthread::pthread_rwlock_timedwrlock|Takes a write lock, giving up if it stays unavailable past a deadline
pthread::pthread_rwlock_unlock|Releases a read-write lock held by the calling thread
pthread::pthread_spin_init|Initializes a spinlock that waiters poll in a busy loop
pthread::pthread_spin_destroy|Destroys a spinlock that is no longer used
pthread::pthread_spin_lock|Locks a spinlock, busy-waiting until it becomes free
pthread::pthread_spin_trylock|Locks a spinlock only if it is free right now, without spinning
pthread::pthread_spin_unlock|Unlocks a spinlock held by the calling thread
pthread::pthread_barrier_init|Initializes a barrier that releases threads once a chosen number have arrived
pthread::pthread_barrier_wait|Waits at a barrier until the required number of threads have all arrived
pthread::pthread_barrier_destroy|Destroys a barrier that is no longer used
pthread::pthread_attr_init|Initializes a thread attribute object with default settings
pthread::pthread_attr_destroy|Destroys a thread attribute object
pthread::pthread_attr_setdetachstate|Sets whether threads created with these attributes start detached or joinable
pthread::pthread_attr_getdetachstate|Reads whether threads created with these attributes start detached or joinable
pthread::pthread_attr_setstacksize|Sets the stack size for threads created with these attributes
pthread::pthread_attr_getstacksize|Reads the stack size set in a thread attribute object
pthread::pthread_attr_setstack|Sets the exact stack memory for threads created with these attributes
pthread::pthread_attr_getstack|Reads the stack memory set in a thread attribute object
pthread::pthread_attr_setguardsize|Sets the guard area size below the stack for threads created with these attributes
pthread::pthread_attr_getguardsize|Reads the guard area size set in a thread attribute object
pthread::pthread_atfork|Registers handlers to run in parent and child around a fork
signal::pthread_kill|Sends a signal to one specific thread of the process
signal::pthread_sigmask|Changes which signals are blocked in the calling thread
pthread::pthread_getschedparam|Reads the scheduling policy and priority of a thread
pthread::pthread_setschedparam|Sets the scheduling policy and priority of a thread
pthread::pthread_setschedprio|Sets just the scheduling priority of a thread
sys::socket::socket|Creates a new socket endpoint for network communication
sys::socket::socketpair|Creates a connected pair of sockets for communication within the machine
sys::socket::bind|Assigns a local address to a socket so peers can reach it
sys::socket::listen|Marks a socket as ready to accept incoming connections, with a queue for pending ones
sys::socket::accept|Accepts an incoming connection on a listening socket and returns a new socket for it
sys::socket::accept4|Accepts an incoming connection like accept, also setting flags on the new socket
sys::socket::connect|Connects a socket to a remote address
sys::socket::shutdown|Shuts down reading, writing, or both on a connected socket
sys::socket::send|Sends data over a connected socket
sys::socket::recv|Receives data from a connected socket
sys::socket::sendto|Sends data to a given address on an unconnected socket
sys::socket::recvfrom|Receives data on a socket and reports the sender's address
sys::socket::sendmsg|Sends a message described by scatter-gather buffers plus optional control data
sys::socket::recvmsg|Receives a message into scatter-gather buffers plus optional control data
sys::socket::sendmmsg|Sends several messages on a socket in one call
sys::socket::recvmmsg|Receives several messages from a socket in one call
sys::socket::setsockopt|Sets an option on a socket, such as timeouts or address reuse
sys::socket::getsockopt|Reads an option currently set on a socket
sys::socket::getsockname|Reports the local address a socket is bound to
sys::socket::getpeername|Reports the remote address a socket is connected to
sys::socket::sockatmark|Reports whether the next data on a socket sits at the out-of-band mark
netdb::getaddrinfo|Resolves a host and service name into a list of socket addresses to try
netdb::freeaddrinfo|Frees the address list returned by getaddrinfo
netdb::getnameinfo|Turns a socket address back into host and service name strings
netdb::gai_strerror|Returns a readable message for a getaddrinfo error code
netdb::gethostbyname|Looks up a host by name and returns its addresses, the older non-reentrant way
arpa::inet::htonl|Converts a 32-bit integer from host byte order to network byte order
arpa::inet::htons|Converts a 16-bit integer from host byte order to network byte order
arpa::inet::ntohl|Converts a 32-bit integer from network byte order to host byte order
arpa::inet::ntohs|Converts a 16-bit integer from network byte order to host byte order
arpa::inet::inet_pton|Parses an IP address written as text into its binary form
arpa::inet::inet_ntop|Formats a binary IP address as readable text
arpa::inet::inet_aton|Parses an IPv4 address written as text into binary form, reporting success
arpa::inet::inet_ntoa|Formats a binary IPv4 address as dotted text
sys::mman::mmap|Maps a file or anonymous memory into the address space so it can be used like an array
sys::mman::munmap|Removes a memory mapping made by mmap
sys::mman::mprotect|Changes the read, write, and execute permissions of mapped pages
sys::mman::mremap|Grows, shrinks, or moves an existing memory mapping
sys::mman::msync|Flushes changes in a mapped file back to storage
sys::mman::madvise|Tells the kernel how mapped pages will be used so it can manage them better
sys::mman::posix_madvise|Gives the kernel portable advice about how mapped pages will be used
sys::mman::mlock|Locks pages in memory so they are never swapped out
sys::mman::munlock|Unlocks pages previously locked in memory
sys::mman::mlockall|Locks all current and future pages of the process in memory
sys::mman::munlockall|Unlocks all pages of the process locked in memory
sys::mman::mincore|Reports which pages of a mapping are currently resident in memory
sys::mman::memfd_create|Creates an anonymous file held only in memory, usable like a regular file descriptor
sys::mman::shm_open|Opens or creates a named shared memory object
sys::mman::shm_unlink|Removes the name of a shared memory object
poll::poll|Waits until any of a set of file descriptors is ready for reading or writing
poll::ppoll|Waits for file descriptor readiness like poll, with a finer timeout and signal mask
sys::epoll::epoll_create|Creates an epoll instance for watching many file descriptors for readiness
sys::epoll::epoll_create1|Creates an epoll instance like epoll_create, with flags such as close-on-exec
sys::epoll::epoll_ctl|Adds, changes, or removes a file descriptor watched by an epoll instance
sys::epoll::epoll_wait|Waits for activity on the many sockets and files watched by an epoll instance
sys::epoll::epoll_pwait|Waits for epoll activity like epoll_wait, atomically swapping the signal mask
sys::eventfd::eventfd|Creates a file descriptor used to signal events between threads or processes by counter
sys::eventfd::eventfd_read|Reads and resets the counter of an eventfd
sys::eventfd::eventfd_write|Adds to the counter of an eventfd to signal waiters
sys::timerfd::timerfd_create|Creates a file descriptor that becomes readable when a timer expires
sys::timerfd::timerfd_settime|Arms or disarms the timer behind a timerfd
sys::timerfd::timerfd_gettime|Reads the time remaining on a timerfd timer
sys::inotify::inotify_init|Creates an inotify instance for watching filesystem changes
sys::inotify::inotify_init1|Creates an inotify instance like inotify_init, with flags such as nonblocking
sys::inotify::inotify_add_watch|Watches a file or directory and reports when it or its contents change
sys::inotify::inotify_rm_watch|Stops watching a file or directory with inotify
semaphore::sem_init|Initializes an unnamed semaphore shared between threads or processes
semaphore::sem_destroy|Destroys an unnamed semaphore that is no longer used
semaphore::sem_open|Opens or creates a named semaphore shared between processes
semaphore::sem_close|Closes a named semaphore handle
semaphore::sem_unlink|Removes the name of a named semaphore
semaphore::sem_wait|Decrements a semaphore, sleeping while its count is zero
semaphore::sem_trywait|Decrements a semaphore only if its count is above zero, without sleeping
semaphore::sem_timedwait|Decrements a semaphore, giving up if the count stays zero past a deadline
semaphore::sem_post|Increments a semaphore, waking a waiter if one is asleep
semaphore::sem_getvalue|Reads the current count of a semaphore
mqueue::mq_open|Opens or creates a POSIX message queue for passing messages between processes
mqueue::mq_close|Closes a message queue handle
mqueue::mq_unlink|Removes the name of a message queue
mqueue::mq_send|Puts a message with a priority onto a message queue
mqueue::mq_receive|Takes the highest-priority message off a message queue, waiting if it is empty
mqueue::mq_timedsend|Puts a message on a queue, giving up if it stays full past a deadline
mqueue::mq_timedreceive|Takes a message off a queue, giving up if it stays empty past a deadline
mqueue::mq_getattr|Reads the limits and current depth of a message queue
mqueue::mq_setattr|Sets flags such as nonblocking on a message queue
mqueue::mq_notify|Asks for a signal or thread callback when a message arrives on an empty queue
aio::aio_read|Starts an asynchronous file read that proceeds while the caller keeps working
aio::aio_write|Starts an asynchronous file write that proceeds while the caller keeps working
aio::aio_error|Reports whether an asynchronous I/O request is still running or how it ended
aio::aio_return|Collects the result of a finished asynchronous I/O request
aio::aio_cancel|Tries to cancel outstanding asynchronous I/O requests
aio::aio_suspend|Waits until at least one of several asynchronous I/O requests finishes
aio::aio_fsync|Asynchronously flushes a file's data to storage
aio::lio_listio|Starts a whole list of asynchronous reads and writes at once
dlfcn::dlopen|Loads a shared library at runtime and returns a handle to it
dlfcn::dlsym|Looks up a function or variable by name inside a loaded shared library
dlfcn::dlclose|Unloads a shared library opened with dlopen when nothing needs it
dlfcn::dlerror|Returns a readable message for the last dynamic loading failure
dlfcn::dladdr|Reports which shared library and symbol a given address belongs to
signal::sigwait|Waits synchronously until one of a set of blocked signals arrives
signal::sigwaitinfo|Waits for one of a set of signals and returns details about it
signal::sigtimedwait|Waits for one of a set of signals, giving up after a timeout
signal::sigqueue|Sends a signal together with an integer or pointer value to a process
signal::sigpending|Reports which blocked signals are currently waiting to be delivered
signal::sigsuspend|Atomically swaps the signal mask and sleeps until a signal arrives
signal::sigaltstack|Installs an alternate stack for signal handlers to run on
signal::psignal|Prints a message describing a signal to standard error
spawn::posix_spawn|Starts a new program in a child process without a separate fork and exec
spawn::posix_spawnp|Starts a new program found through the search path, like posix_spawn
spawn::posix_spawn_file_actions_init|Initializes the list of file operations a spawned child performs before exec
spawn::posix_spawn_file_actions_destroy|Destroys a spawn file actions list
spawn::posix_spawn_file_actions_addopen|Adds opening a file onto a chosen descriptor to a spawn file actions list
spawn::posix_spawn_file_actions_addclose|Adds closing a descriptor to a spawn file actions list
spawn::posix_spawn_file_actions_adddup2|Adds duplicating one descriptor onto another to a spawn file actions list
sys::uio::readv|Reads from a file into several buffers in one call
sys::uio::writev|Writes several buffers to a file in one call
sys::uio::preadv|Reads into several buffers at a chosen file offset without moving the file position
sys::uio::pwritev|Writes several buffers at a chosen file offset without moving the file position
sys::sendfile::sendfile|Sends file contents over a socket without copying them through a user buffer
fcntl::splice|Moves data between a pipe and another descriptor without copying through user memory
fcntl::tee|Duplicates data from one pipe into another without consuming it
fcntl::vmsplice|Moves user memory pages into a pipe without copying
fcntl::fallocate|Reserves disk space for a file ahead of writing it
fcntl::posix_fadvise|Tells the kernel how a file will be accessed so it can prefetch or drop pages
fcntl::posix_fallocate|Ensures space is allocated for a range of a file, extending it if needed
fcntl::openat|Opens a file relative to a directory descriptor instead of the working directory
sys::random::getrandom|Fills a buffer with random bytes from the kernel
regex::regcomp|Compiles a regular expression pattern into a form ready for matching
regex::regexec|Matches a string against a compiled regular expression
regex::regfree|Frees a compiled regular expression
regex::regerror|Returns a readable message for a regular expression error code
search::hsearch|Looks up or inserts an entry in a hash table keyed by string
search::hcreate|Creates a hash table of a chosen capacity for hsearch
search::hdestroy|Destroys the hash table made by hcreate
search::tsearch|Finds or inserts a node in a binary search tree ordered by a comparison function
search::tfind|Finds a node in a binary search tree without inserting it
search::tdelete|Removes a node from a binary search tree
search::twalk|Walks every node of a binary search tree calling a visitor on each
search::lfind|Searches an array linearly for an element matching a key
search::lsearch|Searches an array linearly and appends the key if it is not found
glob::glob|Expands a shell-style wildcard pattern into the list of matching pathnames
glob::globfree|Frees the pathname list returned by glob
fnmatch::fnmatch|Reports whether a string matches a shell-style wildcard pattern
iconv::iconv_open|Opens a converter between two character encodings
iconv::iconv|Converts text from one character encoding to another
iconv::iconv_close|Closes a character encoding converter
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-c-musl-pregloss59" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl-gloss59"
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
