package fixtures.q10;

/// Q10: a record that overrides equals but not hashCode, so equal values can hash differently.
///
/// @param name the name, compared without regard to case
public record RecordEqualsOnly(String name) {

    @Override
    public boolean equals(Object other) {
        return other instanceof RecordEqualsOnly(String n) && n.equalsIgnoreCase(name);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
