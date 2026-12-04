package fixtures.q14;

import java.util.function.Predicate;

/// Added Q14 positive control: a lambda that is exactly `String::isBlank`.
public final class LambdaPlain {

    private LambdaPlain() {
    }

    /// Tells whether text is blank.
    ///
    /// @param text the text
    /// @return whether it is blank
    public static boolean blank(String text) {
        Predicate<String> p = s -> s.isBlank();
        return p.test(text);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
