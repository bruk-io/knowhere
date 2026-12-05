package fixtures.a03;

/// Positive control for SpotBugs HE_EQUALS_NO_HASHCODE: an abstract class with equals and no hashCode.
public abstract class AbstractEqualsOnly {

    /// Returns the key.
    ///
    /// @return the key
    protected abstract String key();

    @Override
    public boolean equals(Object other) {
        return other instanceof AbstractEqualsOnly a && a.key().equals(key());
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
