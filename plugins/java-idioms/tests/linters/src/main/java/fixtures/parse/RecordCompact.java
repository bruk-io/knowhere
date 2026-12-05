package fixtures.parse;

/// Part 1: a record with a compact canonical constructor.
///
/// @param low the lower bound
/// @param high the upper bound, not below `low`
public record RecordCompact(int low, int high) {

    /// Checks the bounds.
    public RecordCompact {
        if (low > high) {
            throw new IllegalArgumentException("low %d is above high %d".formatted(low, high));
        }
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
