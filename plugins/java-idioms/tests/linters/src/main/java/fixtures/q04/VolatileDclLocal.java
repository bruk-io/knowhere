package fixtures.q04;

/// Q4: correct double-checked locking on a volatile field, reading the field once into a local.
public final class VolatileDclLocal {

    private volatile Object value;

    /// Returns the lazily created value.
    ///
    /// @return the value
    public Object get() {
        Object result = value;
        if (result == null) {
            synchronized (this) {
                result = value;
                if (result == null) {
                    result = new Object();
                    value = result;
                }
            }
        }
        return result;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
