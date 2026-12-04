package fixtures.q04;

/// Q4: correct double-checked locking on a volatile field.
public final class VolatileDcl {

    private volatile Object value;

    /// Returns the lazily created value.
    ///
    /// @return the value
    public Object get() {
        if (value == null) {
            synchronized (this) {
                if (value == null) {
                    value = new Object();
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
