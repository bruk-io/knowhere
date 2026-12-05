package fixtures.q01;

/// Q1 positive control: an enum switch expression that covers every constant and has a `default`.
public final class EnumAllCasesWithDefault {

    private EnumAllCasesWithDefault() {
    }

    /// A traffic light colour.
    public enum Light { RED, AMBER, GREEN }

    /// Tells whether traffic may go.
    ///
    /// @param light the light
    /// @return true when traffic may go
    public static boolean go(Light light) {
        return switch (light) {
            case RED, AMBER -> false;
            case GREEN -> true;
            default -> false;
        };
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
