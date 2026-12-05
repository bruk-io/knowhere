package fixtures.q03;

import java.io.FileInputStream;
import java.io.IOException;

/// Q3b: a resource that is opened and never closed. PMD CloseResource should fire.
public final class NeverClosed {

    private NeverClosed() {
    }

    /// Reads the first byte of a file and leaks the stream.
    ///
    /// @param path the file to read
    /// @return the first byte, or -1 at end of file
    /// @throws IOException if the file cannot be read
    public static int firstByte(String path) throws IOException {
        FileInputStream in = new FileInputStream(path);
        return in.read();
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
