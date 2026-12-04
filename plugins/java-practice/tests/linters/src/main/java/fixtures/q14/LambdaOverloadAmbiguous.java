package fixtures.q14;

import java.util.function.Function;

/// Added Q14: a lambda calling an overloaded method. `Integer::toString` would not compile here
/// (static toString(int) and instance toString() are both applicable), so PMD
/// LambdaCanBeMethodReference must stay quiet.
public final class LambdaOverloadAmbiguous {

    private LambdaOverloadAmbiguous() {
    }

    /// Formats a number.
    ///
    /// @param n the number
    /// @return its decimal text
    public static String format(Integer n) {
        Function<Integer, String> f = i -> Integer.toString(i);
        return f.apply(n);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
