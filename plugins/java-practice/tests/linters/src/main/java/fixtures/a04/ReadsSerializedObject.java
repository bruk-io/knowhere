package fixtures.a04;

import java.io.IOException;
import java.io.InputStream;
import java.io.ObjectInputStream;

/// A4 (added): reads an object through Java serialization, for Error Prone
/// BanSerializableRead, which the shipped flags switch on.
public final class ReadsSerializedObject {

    private ReadsSerializedObject() {
    }

    /// Reads one object from a stream.
    ///
    /// @param in the stream
    /// @return the object read
    /// @throws IOException if the stream cannot be read
    /// @throws ClassNotFoundException if the object's class is not on the class path
    public static Object read(InputStream in) throws IOException, ClassNotFoundException {
        try (var objects = new ObjectInputStream(in)) {
            return objects.readObject();
        }
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
