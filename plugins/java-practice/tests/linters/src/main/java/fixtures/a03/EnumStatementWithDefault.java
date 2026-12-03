package fixtures.a03;

/// Positive control for Error Prone UnnecessaryDefaultInEnumSwitch: an enum switch statement that
/// covers every constant and also has a default.
public final class EnumStatementWithDefault {

    private EnumStatementWithDefault() {
    }

    /// A traffic light colour.
    public enum Light { RED, AMBER, GREEN }

    /// Prints whether traffic may go.
    ///
    /// @param light the light
    public static void print(Light light) {
        switch (light) {
            case RED:
            case AMBER:
                System.out.println("stop");
                break;
            case GREEN:
                System.out.println("go");
                break;
            default:
                throw new AssertionError(light);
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
