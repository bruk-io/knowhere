package fixtures.q16;

import java.util.List;
import java.util.function.Function;

/// Added Q16 positive control for the naming checks: badly named variables of each kind.
public final class BadNames {

    private BadNames() {
    }

    /// Exercises each badly named variable.
    ///
    /// @param texts numbers as text
    /// @param thing anything
    /// @return a number derived from the inputs
    public static int run(List<String> texts, Object thing) {
        Function<Integer, Integer> twice = Bad_Lambda -> Bad_Lambda * 2;
        int Bad_Local = 0;
        final int Bad_Final = 1;
        int var = 2;
        for (String t : texts) {
            try {
                Bad_Local += Integer.parseInt(t);
            } catch (NumberFormatException Bad_Catch) {
                Bad_Local -= Bad_Catch.getMessage().length();
            }
        }
        if (thing instanceof String Bad_Pattern) {
            Bad_Local += Bad_Pattern.length();
        }
        return twice.apply(Bad_Local + Bad_Final + var);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
