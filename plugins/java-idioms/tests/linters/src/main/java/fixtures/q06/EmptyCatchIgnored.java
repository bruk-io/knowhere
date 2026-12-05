package fixtures.q06;

/// Q6 reference: an empty catch block whose parameter is named `ignored` (PMD's default allowance).
public final class EmptyCatchIgnored {

    private EmptyCatchIgnored() {
    }

    /// Parses a number, keeping the fallback when the text is not a number.
    ///
    /// @param text the text to parse
    /// @param fallback the value returned when the text is not a number
    /// @return the parsed number or the fallback
    public static int parseOr(String text, int fallback) {
        int result = fallback;
        try {
            result = Integer.parseInt(text);
        } catch (NumberFormatException ignored) {
        }
        return result;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
