# Strings and building them

Items 62 and 63.

## Concatenation and builders (item 63)

Since JDK 9 (JEP 280) javac compiles `+` to an `invokedynamic` call into `StringConcatFactory`. One concatenation expression of any length is as fast as hand-written builder code, so write it with `+` and do not rewrite it. The compiler optimises one expression only: in a loop, each iteration builds a new string from the whole accumulated one, which is quadratic overall.

| Situation | Use |
|---|---|
| One expression, any number of operands | `+` |
| Joining items with a delimiter | `String.join`, `Collectors.joining`, `StringJoiner` |
| Accumulating across iterations or branches, with logic | `StringBuilder` |
| Repeating text | `"-".repeat(n)` |
| Shared between threads (rare) | `StringBuffer`, otherwise never |

Never depend on how `+` is compiled; the `String` javadoc leaves it to the compiler.

```java
import java.util.List;
import java.util.stream.Collectors;

class Report {
    // avoid: quadratic
    static String idsSlow(List<Long> ids) {
        String out = "";
        for (Long id : ids) {
            out += id + ",";
        }
        return out;
    }

    // avoid: a builder for one expression
    static String labelSlow(String name, int n) {
        return new StringBuilder().append(name).append('#').append(n).toString();
    }

    // prefer
    static String ids(List<Long> ids) {
        return ids.stream().map(String::valueOf).collect(Collectors.joining(","));
    }

    static String label(String name, int n) {
        return name + '#' + n;
    }

    // a loop with logic: a builder
    static String positiveIds(List<Long> ids) {
        var sb = new StringBuilder(ids.size() * 8);
        for (Long id : ids) {
            if (id > 0) {
                if (!sb.isEmpty()) sb.append(',');
                sb.append(id);
            }
        }
        return sb.toString();
    }
}
```

Log messages: do not concatenate. With concatenation the message is built even when the level is off. Use `{}` placeholders (SLF4J, Log4j 2) or a `Supplier` overload (`java.util.logging`, `System.Logger`) for values that are costly to compute.

```java
import java.util.logging.Logger;

class Audit {
    private static final Logger LOG = Logger.getLogger(Audit.class.getName());

    static void failed(String user, int attempts) {
        // avoid: the string is built even if FINE is off
        LOG.fine("login failed for " + user + " after " + attempts);
        // prefer: built only when FINE is on
        LOG.fine(() -> "login failed for " + user + " after " + attempts);
    }
}
```

Two small traps: `new StringBuilder('x')` calls the capacity constructor, not "start with x" (Error Prone `StringBuilderInitWithChar`); and `StringBuffer` is legitimate only where an older API requires it or one instance is shared across threads.

Enforcement:
- `string-plus-equals-in-loop` is a prefilter that also matches `int` accumulators; PMD `UseStringBufferForStringAppends` and SpotBugs `SBSC_USE_STRINGBUFFER_CONCATENATION` see types and fire on both `s += x` and `s = s + x`.
- `string-buffer-new` for `StringBuffer`.
- `logger-concat-message` for concatenated log messages; PMD `GuardLogStatement` and `InvalidLogMessageFormat` are related.
- Error Prone `UnnecessaryStringBuilder` (on by default) flags the explicit builder in a one-expression case and leaves loops alone.
- A `+=` on a string declared inside the loop body is harmless; suppress per site.

## Strings as data, text blocks and templates (item 62)

Model values as enums, records or sealed types, not as encoded strings. That part is unchanged.

For multi-line text, use a text block (final since 15) with `formatted()`. `formatted(args)` is `String.format(this, args)` and chains onto a text block.

String templates do not exist on JDK 25. They were preview in 21 (JEP 430) and 22 (JEP 459), then withdrawn before 23; they are neither final nor preview now, and no replacement is in 25. Never write `STR."Hello \{name}"` and never suggest `--enable-preview` for it.

```java
import java.time.LocalDate;

class Notice {
    // avoid: a concatenated multi-line literal
    static String reminderOld(String member, String title, LocalDate due) {
        return "Hello " + member + ",\n" +
               "\n" +
               "Your loan of \"" + title + "\" is due on " + due + ".\n" +
               "Please return or renew it.\n";
    }

    // prefer
    static String reminder(String member, String title, LocalDate due) {
        return """
            Hello %s,

            Your loan of "%s" is due on %s.
            Please return or renew it.
            """.formatted(member, title, due);
    }
}
```

`formatted()` does not escape. For JSON, XML or SQL, use the library's builder or parameter binding.

Enforcement: Error Prone `StringConcatToTextBlock`, `FormatString`, `OrphanedFormatString` (a format string never passed to a formatting call), `MisleadingEscapedSpace`. Template syntax needs no check: javac rejects it. A ban on `--enable-preview` belongs in the build configuration. The stringly-typed design question is judgement.
