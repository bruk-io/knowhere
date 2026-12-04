package fixtures.q15;

/// Added Q15: a nested record with a name that breaks the class naming convention.
public final class BadRecordName {

    private BadRecordName() {
    }

    /// A record named in snake case.
    ///
    /// @param amount the amount
    public record money_amount(long amount) {
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
