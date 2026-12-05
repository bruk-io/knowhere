package fixtures.q16;

import java.util.List;
import java.util.function.BiFunction;

/// Added Q16 positive control: the same code with named but unused variables.
public final class NamedUnused {

    private NamedUnused() {
    }

    /// A pair.
    ///
    /// @param left the left value
    /// @param right the right value
    public record Pair(int left, int right) {
    }

    /// Exercises each named but unused variable.
    ///
    /// @param texts numbers as text
    /// @param pair a pair
    /// @return a number derived from the inputs
    public static int run(List<String> texts, Object pair) {
        BiFunction<Integer, Integer, Integer> first = (a, unusedB) -> a;
        int parsed = 0;
        for (String t : texts) {
            try {
                parsed += Integer.parseInt(t);
            } catch (NumberFormatException e) {
                parsed -= 1;
            }
        }
        boolean removed = texts.removeIf(String::isBlank);
        if (pair instanceof Pair(int left, int right)) {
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
