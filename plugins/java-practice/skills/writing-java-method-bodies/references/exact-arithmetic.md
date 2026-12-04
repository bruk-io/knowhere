# Exact arithmetic and money

Item 60.

Money and other exact decimals are `BigDecimal` built from a string or `BigDecimal.valueOf`, or integer minor units in a `long` (cents). Never `double` or `float`. Never `new BigDecimal(double)`: it carries the binary error (`new BigDecimal(0.1)` prints 0.1000000000000000055511151231257827021181583404541015625; `BigDecimal.valueOf(0.1)` is 0.1). `0.1 + 0.2` is `0.30000000000000004`. Unchanged on JDK 25.

`BigDecimal` traps, all run on 25:
- `equals` compares scale, so `new BigDecimal("2.0").equals(new BigDecimal("2.00"))` is false. Use `compareTo(..) == 0` (Error Prone `BigDecimalEquals`).
- `divide` without a scale or `MathContext` throws `ArithmeticException` when the result does not terminate (`ONE.divide(3)`). Pass a scale and a `RoundingMode`.
- Choose the rounding mode on purpose and state it in code.

With `long` minor units, overflow wraps silently (`Long.MAX_VALUE + 1` is negative). Use `Math.addExact`, `subtractExact` and `multiplyExact`, which throw `ArithmeticException` on overflow. Keep the currency next to the amount in a record rather than passing a bare `long`.

Do not compare floating-point values with `==`. For non-money floats, compare within a tolerance, and remember `Math.round(2.5)` is 3 but `Math.round(-2.5)` is -2.

```java
import java.math.BigDecimal;
import java.math.RoundingMode;

class Money {
    record Cents(long amount) {
        Cents plus(Cents other) { return new Cents(Math.addExact(amount, other.amount)); }
        Cents times(int qty) { return new Cents(Math.multiplyExact(amount, (long) qty)); }
    }

    // avoid
    static double totalOld(double price, int qty) {
        return price * qty;
    }

    // prefer: BigDecimal built from a string or valueOf, rounding stated
    static BigDecimal total(BigDecimal price, int qty) {
        return price.multiply(BigDecimal.valueOf(qty)).setScale(2, RoundingMode.HALF_EVEN);
    }

    static BigDecimal share(BigDecimal total, int ways) {
        return total.divide(BigDecimal.valueOf(ways), 2, RoundingMode.HALF_EVEN);
    }

    static boolean sameAmount(BigDecimal a, BigDecimal b) {
        return a.compareTo(b) == 0;
    }

    static BigDecimal parse(String text) {
        return new BigDecimal(text);   // a String constructor is exact
    }
}
```

Enforcement:
- `money-as-floating-point` matches a `float` or `double` field, local or parameter whose name contains a money word. It is a name heuristic: distances, scores and geometry named `total` are false positives; tune the regex or suppress.
- Error Prone `BigDecimalLiteralDouble`, `BigDecimalEquals`, `FloatingPointLiteralPrecision`; PMD `AvoidDecimalLiteralsInBigDecimalConstructor`; SpotBugs `DMI_BIGDECIMAL_CONSTRUCTED_FROM_DOUBLE` and `FE_FLOATING_POINT_EQUALITY`.
