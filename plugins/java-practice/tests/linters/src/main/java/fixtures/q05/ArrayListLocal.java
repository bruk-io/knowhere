package fixtures.q05;

import java.util.ArrayList;

/// Added to Q5: a local declared with the explicit concrete type ArrayList (compare VarArrayList).
public final class ArrayListLocal {

    private ArrayListLocal() {
    }

    /// Builds a list of greetings.
    ///
    /// @param name who to greet
    /// @return how many greetings were built
    public static int greetings(String name) {
        ArrayList<String> lines = new ArrayList<>();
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
