package fixtures.parse;

/// Part 1: a sealed interface with record cases and an exhaustive pattern `switch` with record patterns.
public final class SealedSwitch {

    private SealedSwitch() {
    }

    /// A shape.
    public sealed interface Shape permits Circle, Rect {
    }

    /// A circle.
    ///
    /// @param radius the radius
    public record Circle(double radius) implements Shape {
    }

    /// A rectangle.
    ///
    /// @param width the width
    /// @param height the height
    public record Rect(double width, double height) implements Shape {
    }

    /// Computes the area of a shape.
    ///
    /// @param shape the shape
    /// @return its area
    public static double area(Shape shape) {
        return switch (shape) {
            case Circle(double r) -> Math.PI * r * r;
            case Rect(double w, double h) -> w * h;
        };
    }

    // Canary: each tool must report something here, which proves it analysed this file:
    // Error Prone DeadException, PMD StringInstantiation, SpotBugs DM_STRING_CTOR, and
    // Checkstyle MethodName (the name is not camel case).
    static String canary_check() {
        new IllegalStateException("canary");
        return new String("canary");
    }
}
