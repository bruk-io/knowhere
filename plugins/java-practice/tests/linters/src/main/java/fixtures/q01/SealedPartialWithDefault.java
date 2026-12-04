package fixtures.q01;

/// Q1 negative: a sealed switch that covers only some cases, so the `default` is needed.
public final class SealedPartialWithDefault {

    private SealedPartialWithDefault() {
    }

    /// A shape.
    public sealed interface Shape permits Circle, Square {
    }

    /// A circle.
    ///
    /// @param radius the radius
    public record Circle(double radius) implements Shape {
    }

    /// A square.
    ///
    /// @param side the side length
    public record Square(double side) implements Shape {
    }

    /// Tells whether a shape is round.
    ///
    /// @param shape the shape
    /// @return true for a circle
    public static boolean round(Shape shape) {
        return switch (shape) {
            case Circle c -> true;
            default -> false;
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
