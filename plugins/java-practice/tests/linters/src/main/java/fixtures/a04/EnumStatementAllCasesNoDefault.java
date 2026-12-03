package fixtures.a04;

/// A4 (added): an old-style enum switch statement that lists every constant and has no
/// `default`. Error Prone UnnecessaryDefaultInEnumSwitch asks for exactly this form, so no
/// shipped check may demand a `default` here.
public final class EnumStatementAllCasesNoDefault {

    private EnumStatementAllCasesNoDefault() {
    }

    /// A traffic light colour.
    public enum Light { RED, AMBER, GREEN }

    /// Says whether traffic may go.
    ///
    /// @param light the light
    /// @return true for green
    public static boolean mayGo(Light light) {
        boolean go = false;
        switch (light) {
            case RED:
            case AMBER:
                go = false;
                break;
            case GREEN:
                go = true;
                break;
        }
        return go;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
