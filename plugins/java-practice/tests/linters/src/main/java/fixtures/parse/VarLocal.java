package fixtures.parse;

import java.util.Map;

/// Part 1: `var` local variables, including in an enhanced `for` and a lambda parameter list.
public final class VarLocal {

    private VarLocal() {
    }

    /// Counts the entries whose value is above a limit.
    ///
    /// @param scores names to scores
    /// @param limit the limit
    /// @return how many scores are above the limit
    public static int countAbove(Map<String, Integer> scores, int limit) {
        var count = 0;
        for (var entry : scores.entrySet()) {
            if (entry.getValue() > limit) {
                count++;
            }
        }
        java.util.function.BiFunction<Integer, Integer, Integer> sum = (var a, var b) -> a + b;
        return sum.apply(count, 0);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
