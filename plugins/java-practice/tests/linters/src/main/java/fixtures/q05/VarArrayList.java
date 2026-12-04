package fixtures.q05;

import java.util.ArrayList;

/// Q5: a `var` local initialised with `new ArrayList<>()`. Its inferred type is ArrayList.
public final class VarArrayList {

    private VarArrayList() {
    }

    /// Builds a list of greetings.
    ///
    /// @param name who to greet
    /// @return how many greetings were built
    public static int greetings(String name) {
        var lines = new ArrayList<>();
        lines.add("hello " + name);
        lines.add("goodbye " + name);
        return lines.size();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
