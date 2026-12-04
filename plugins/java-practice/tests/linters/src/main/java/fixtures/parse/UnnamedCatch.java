package fixtures.parse;

/// Part 1: an unnamed `_` catch parameter (JEP 456, final in JDK 22).
public final class UnnamedCatch {

    private UnnamedCatch() {
    }

    /// Parses a number, falling back to a default.
    ///
    /// @param text the text to parse
    /// @param fallback the value returned when the text is not a number
    /// @return the parsed number or the fallback
    public static int parseOr(String text, int fallback) {
        try {
            return Integer.parseInt(text);
        } catch (NumberFormatException _) {
            return fallback;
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
