package fixtures.q13;

/// Q13: synchronising on a value-based class instance (javac identity, formerly synchronization).
public final class SynchronizeOnInteger {

    private final Integer lock = 42;
    private int count;

    /// Adds one to the count.
    public void increment() {
        synchronized (lock) {
            count++;
        }
    }

    /// Returns the count.
    ///
    /// @return the count
    public int count() {
        return count;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
