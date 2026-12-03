# Allow-list filters for legacy streams, built from what the stream really holds

Item 85 on JDK 25, for legacy code that still reads Java serialization. Filters reduce the risk; they do not make untrusted deserialization safe. Removing the stream ([replacing-java-serialization.md](replacing-java-serialization.md)) is still the goal.

## Bytes from outside one trust domain need a filter

Any process that reads Java-serialized bytes not produced and consumed inside one trust domain: network, files, queues, caches, session stores, RMI and JMX.

## Practice

- Put an allow-list filter on every `ObjectInputStream` with `setObjectInputFilter`, and set a JVM-wide `jdk.serialFilter` at launch so streams created inside libraries are covered too.
- Allow-lists end in `!*` and carry size and depth limits (`maxdepth`, `maxrefs`, `maxbytes`, `maxarray`). Limits are checked before class patterns. A reject-list cannot list every gadget class.
- One global filter suffices for a single-context application. When code paths need different allow-lists, use a filter factory (`ObjectInputFilter.Config.setSerialFilterFactory`, or the `jdk.serialFilterFactory` property; JDK 17, JEP 415), which can choose by thread, caller, module or class loader without each stream's creator opting in. JDK 17 also added `ObjectInputFilter.allowFilter`, `rejectFilter`, `merge` and `rejectUndecidedClass`.
- Pattern syntax (JEP 290, JDK 9): `!` rejects, `module/` prefixes a module, `pkg.*` matches a package, `pkg.**` its subpackages, a trailing `*` matches a prefix, `;` separates.
- Build the allow-list by testing real streams. The filter is asked about every class in the stream, JDK internals included, and the class a `readResolve` returns.

## Example

For a record holding a `List.copyOf(...)`, the filter on JDK 25 is asked about `FilterDemo$Batch`, `java.util.CollSer`, `[Ljava.lang.Object;` and `java.util.ImmutableCollections$List12`. An allow-list naming only the record rejects the stream; the second list reads it.

```java
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InvalidClassException;
import java.io.ObjectInputFilter;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;
import java.util.List;

public final class FilterDemo {
    record Batch(List<String> ids) implements Serializable {
        Batch { ids = List.copyOf(ids); }
    }

    static Object read(byte[] bytes, String pattern) throws Exception {
        try (var in = new ObjectInputStream(new ByteArrayInputStream(bytes))) {
            in.setObjectInputFilter(ObjectInputFilter.Config.createFilter(pattern));
            return in.readObject();
        }
    }

    public static void main(String[] args) throws Exception {
        var bytes = new ByteArrayOutputStream();
        try (var out = new ObjectOutputStream(bytes)) {
            out.writeObject(new Batch(List.of("a", "b")));
        }
        byte[] data = bytes.toByteArray();

        // print every class the filter is asked about
        try (var in = new ObjectInputStream(new ByteArrayInputStream(data))) {
            in.setObjectInputFilter(info -> {
                if (info.serialClass() != null) System.out.println("asked: " + info.serialClass().getName());
                return ObjectInputFilter.Status.UNDECIDED;
            });
            in.readObject();
        }

        try {
            read(data, "FilterDemo$Batch;!*");
        } catch (InvalidClassException e) {
            System.out.println("record only: " + e.getMessage());   // filter status: REJECTED
        }
        System.out.println(read(data,
            "FilterDemo$Batch;java.util.CollSer;java.util.ImmutableCollections$*;java.lang.Object;"
            + "maxdepth=5;maxrefs=100;maxbytes=4096;!*"));
    }
}
```

A JVM-wide filter goes on the launch line, for example `-Djdk.serialFilter='com.example.dto.*;maxdepth=5;maxbytes=65536;!*'`. With no filter factory set, a stream's own filter replaces the JVM-wide one for that stream instead of adding to it: run with that launch line, the example above still reads `Batch`, which the JVM-wide list does not allow. Where both must apply, combine them with `ObjectInputFilter.merge` or a filter factory.

## Enforcement

- `new-object-input-stream`: `new ObjectInputStream(...)` in a method or constructor that never calls `setObjectInputFilter`. A JVM-wide filter is invisible to it, as is a filter set in another method.
- Also require `jdk.serialFilter` in the launch configuration: a build check (grep the launch config), not ast-grep.
- False positives: streams over files the process itself just wrote (temp files, in-process deep copies). Suppress at the call with a comment naming the trust reason.
