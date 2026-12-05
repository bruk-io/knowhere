package fixtures.q10;

/// Q10: a plain public record. Its components become private final fields.
///
/// @param x the x coordinate
/// @param y the y coordinate
public record RecordComponents(int x, int y) {

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
