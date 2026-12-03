package fixtures.a03;

import java.util.HashMap;

/// Positive control for Checkstyle IllegalType: a field typed HashMap, which its defaults list.
public final class HashMapField {

    private final HashMap<String, Integer> counts = new HashMap<>();

    /// Counts a word.
    ///
    /// @param word the word
    public void add(String word) {
        counts.merge(word, 1, Integer::sum);
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
