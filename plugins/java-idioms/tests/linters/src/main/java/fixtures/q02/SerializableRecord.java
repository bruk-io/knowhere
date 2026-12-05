package fixtures.q02;

import java.io.Serializable;

/// Q2: a record implementing Serializable with no serialVersionUID. Records ignore the field
/// (their UID is 0L unless declared), so a missing UID is not a defect.
///
/// @param x the x coordinate
/// @param y the y coordinate
public record SerializableRecord(int x, int y) implements Serializable {

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
