package fixtures.q02;

import java.io.Serializable;

/// Q2 positive control: a class implementing Serializable with no serialVersionUID.
public final class SerializableClassNoUid implements Serializable {

    private final int x;

    /// Creates a value.
    ///
    /// @param x the value
    public SerializableClassNoUid(int x) {
        this.x = x;
    }

    /// Returns the value.
    ///
    /// @return the value
    public int x() {
        return x;
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
