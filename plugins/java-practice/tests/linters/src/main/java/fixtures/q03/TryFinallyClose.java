package fixtures.q03;

import java.io.FileInputStream;
import java.io.IOException;

/// Added to Q3: the pre-Java-7 form, closing in `finally`. PMD UseTryWithResources should fire (note 07).
public final class TryFinallyClose {

    private TryFinallyClose() {
    }

    /// Reads the first byte of a file.
    ///
    /// @param path the file to read
    /// @return the first byte, or -1 at end of file
    /// @throws IOException if the file cannot be read
    public static int firstByte(String path) throws IOException {
        FileInputStream in = new FileInputStream(path);
        try {
            return in.read();
        } finally {
            in.close();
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
