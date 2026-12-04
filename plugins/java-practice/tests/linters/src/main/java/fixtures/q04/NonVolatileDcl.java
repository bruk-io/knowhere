package fixtures.q04;

/// Q4: broken double-checked locking, the same shape as VolatileDcl without `volatile`.
public final class NonVolatileDcl {

    private Object value;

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
