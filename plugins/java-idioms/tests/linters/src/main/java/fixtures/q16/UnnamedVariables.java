package fixtures.q16;

import java.util.List;
import java.util.function.BiFunction;

/// Added Q16: the unnamed variable `_` as a lambda parameter, a catch parameter, an unused local
/// and a record pattern component.
public final class UnnamedVariables {

    private UnnamedVariables() {
    }

    /// A pair.
    ///
    /// @param left the left value
    /// @param right the right value
    public record Pair(int left, int right) {
    }

    /// Exercises each use of `_`.
    ///
    /// @param texts numbers as text
    /// @param pair a pair
    /// @return a number derived from the inputs
    public static int run(List<String> texts, Object pair) {
        BiFunction<Integer, Integer, Integer> first = (a, _) -> a;
        int parsed = 0;
        for (String t : texts) {
            try {
                parsed += Integer.parseInt(t);
            } catch (NumberFormatException _) {
                parsed -= 1;
            }
        }
        var _ = texts.removeIf(String::isBlank);
        if (pair instanceof Pair(int left, _)) {
            parsed += left;
        }
        return first.apply(parsed, 0);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
