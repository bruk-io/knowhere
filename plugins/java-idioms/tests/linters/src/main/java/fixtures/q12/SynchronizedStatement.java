package fixtures.q12;

/// Q12: a synchronized statement on a private lock.
public final class SynchronizedStatement {

    private final Object lock = new Object();
    private int count;

    /// Adds one to the count.
    ///
    /// @return the new count
    public int increment() {
        synchronized (lock) {
            return ++count;
        }
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
