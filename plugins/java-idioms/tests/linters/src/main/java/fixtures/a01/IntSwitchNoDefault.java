package fixtures.a01;

/// Added A1 positive control: an old-style int switch statement with no `default`.
public final class IntSwitchNoDefault {

    private IntSwitchNoDefault() {
    }

    /// Prints a day name for 1 or 2 and nothing otherwise.
    ///
    /// @param day the day number
    public static void print(int day) {
        switch (day) {
            case 1:
                System.out.println("Monday");
                break;
            case 2:
                System.out.println("Tuesday");
                break;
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
