package fixtures.q12;

/// Q12: a synchronized method.
public final class SynchronizedMethod {

    private int count;

    /// Adds one to the count.
    ///
    /// @return the new count
    public synchronized int increment() {
        return ++count;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
