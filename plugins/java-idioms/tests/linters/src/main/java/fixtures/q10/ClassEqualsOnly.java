package fixtures.q10;

/// Q10 positive control: a class that overrides equals but not hashCode.
public final class ClassEqualsOnly {

    private final String name;

    /// Creates a value.
    ///
    /// @param name the name
    public ClassEqualsOnly(String name) {
        this.name = name;
    }

    @Override
    public boolean equals(Object other) {
        return other instanceof ClassEqualsOnly c && c.name.equalsIgnoreCase(name);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
