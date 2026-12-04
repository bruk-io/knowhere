package fixtures.a03;

/// Positive control for SpotBugs DC_PARTIALLY_CONSTRUCTED: a volatile double-checked lock that
/// changes the object after publishing it.
public final class PartiallyConstructed {

    private volatile StringBuilder value;

    /// Returns the lazily created value.
    ///
    /// @return the value
    public StringBuilder get() {
        if (value == null) {
            synchronized (this) {
                if (value == null) {
                    value = new StringBuilder();
                    value.append("ready");
                }
            }
        }
        return value;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
