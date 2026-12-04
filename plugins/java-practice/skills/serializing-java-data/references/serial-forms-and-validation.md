# Records changed serial forms, validation and stand-ins

Items 87, 88 and 90 on JDK 25. Records changed all three: a record's serial form is its components, and deserialization goes through its canonical constructor.

## A record's form is its components, and `writeObject` is ignored there (item 87)

- A record: accept the component-derived form. `writeObject`, `readObject`, `readObjectNoData`, `writeExternal`, `readExternal` and `serialPersistentFields` are ignored for records (serialization specification 1.13), so the custom-form techniques for classes do not exist there, and javac `-Xlint:serial` warns that they are not effective. `writeReplace` and `readResolve` do apply to records: on JDK 25 both took effect in a round trip, as the specification says, although the `Serializable` javadoc reads as if they were ignored.
- When the stored form must stay stable while the class changes, decouple it: `writeReplace` returns a purpose-built record. Do not reach for `writeObject`.
- A non-record class: the default form writes every non-transient field, so it fits only when those fields are exactly what should be stored. Otherwise put a record in the stream in the class's place (below) rather than hand-writing `writeObject` and `readObject`.
- Evolution: adding or removing a record component changes the form. A component missing from the stream arrives as its type's default value and is passed to the canonical constructor, so that constructor must accept defaults for components added later.
- Cycles through record components are not preserved: the record's handle is null while its components are read.

Enforcement: judgement. javac `-Xlint:serial` catches the record methods that are ignored; SpotBugs `SE_TRANSIENT_FIELD_NOT_RESTORED` and `SE_BAD_FIELD` cover parts of the default-form mistakes on classes.

## The canonical constructor validates every deserialized record (item 88)

The stream chooses every field value, so treat what comes out of it as untrusted input.

- A record: put all validation, and the copying of mutable components, in the canonical (usually compact) constructor. There is no `readObject` to write. A copy such as `values = List.copyOf(values)` applies to deserialized data too.
- A non-record class: put a record in the stream in its place (below), so reading goes through the class's own factory or constructor. Otherwise `readObject` must check every invariant and copy every mutable field.
- Filters ([filtering-object-streams.md](filtering-object-streams.md)) are a second layer, not a substitute for validation.

The example runs on JDK 25: it writes `Range(1, 2)`, swaps the two ints in the bytes, and reading the stream fails with `java.io.InvalidObjectException: lo > hi` because the compact constructor ran.

```java
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;
import java.nio.ByteBuffer;

public final class RangeTamper {
    // prefer: the canonical constructor is the only place invariants are checked
    record Range(int lo, int hi) implements Serializable {
        Range {
            if (lo > hi) throw new IllegalArgumentException("lo > hi");
        }
    }

    public static void main(String[] args) throws Exception {
        var bytes = new ByteArrayOutputStream();
        try (var out = new ObjectOutputStream(bytes)) {
            out.writeObject(new Range(1, 2));
        }
        byte[] data = bytes.toByteArray();
        // primitive fields are written in name order (hi, lo) as the last 8 bytes; swap them
        var tail = ByteBuffer.wrap(data, data.length - 8, 8);
        int hi = tail.getInt(), lo = tail.getInt();
        ByteBuffer.wrap(data, data.length - 8, 8).putInt(lo).putInt(hi);
        try (var in = new ObjectInputStream(new ByteArrayInputStream(data))) {
            System.out.println(in.readObject());
        } catch (Exception e) {
            System.out.println(e);
        }
    }
}
```

The same `Range` written as a final class with two `int` fields, the same check in its constructor and the default form reads the swapped bytes as `lo=2, hi=1` on JDK 25: default deserialization never calls that constructor.

Enforcement:

- `readobject-no-validation`: a `readObject` that calls `defaultReadObject()` and contains no `throw` and no `Objects.requireNonNull`. A review trigger; it fires on classes with no invariants and on validation done in a helper. Suppress with `// ast-grep-ignore: readobject-no-validation` on the line above.
- SpotBugs `SE_METHOD_MUST_BE_PRIVATE` and `SE_TRANSIENT_FIELD_NOT_RESTORED`. No rule checks that a `readObject` body validates.

## A private record behind `writeReplace` for classes that are not records (item 90)

For a class that is not a record but must be `Serializable`, let a record travel in its place:

- `writeReplace` hands the stream a private nested record holding the state you want stored, in the form you want stored.
- That record's `readResolve` rebuilds the object through the class's public factory or constructor, so the same checks run as for any other caller.
- The class's own `readObject` throws `InvalidObjectException`. A stream written by `ObjectOutputStream` never names the class, so one that does was built by hand.

A record content with its component form needs none of this: it already deserializes through its canonical constructor. Because the stand-in is a record, any checks of its own live in its canonical constructor. Mark each of these methods `@Serial`.

```java
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InvalidObjectException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serial;
import java.io.Serializable;

// Held in kelvin, stored in Celsius: the stored form can outlive the field layout.
public final class Temperature implements Serializable {
    @Serial private static final long serialVersionUID = 1L;
    private final double kelvin;

    private Temperature(double kelvin) { this.kelvin = kelvin; }

    public static Temperature ofCelsius(double celsius) {
        double k = celsius + 273.15;
        if (k < 0) throw new IllegalArgumentException(celsius + " C is below absolute zero");
        return new Temperature(k);
    }

    public double celsius() { return kelvin - 273.15; }

    // what goes into the stream: the Stored record, never the kelvin field
    @Serial
    private Object writeReplace() { return new Stored(celsius()); }

    // only a hand-made stream names Temperature itself
    @Serial
    private void readObject(ObjectInputStream in) throws InvalidObjectException {
        throw new InvalidObjectException("Temperature is read only as Temperature.Stored");
    }

    private record Stored(double celsius) implements Serializable {
        @Serial
        private Object readResolve() { return ofCelsius(celsius); }   // the public factory validates
    }

    public static void main(String[] args) throws Exception {
        var bytes = new ByteArrayOutputStream();
        try (var out = new ObjectOutputStream(bytes)) { out.writeObject(ofCelsius(21.5)); }
        try (var in = new ObjectInputStream(new ByteArrayInputStream(bytes.toByteArray()))) {
            Temperature t = (Temperature) in.readObject();
            System.out.println("celsius after round trip: " + t.celsius());
        }
    }
}
```

Enforcement: `writereplace-without-readobject` (a class with `writeReplace` and no `readObject`; records, enums and trivial substitutions are false positives, suppress per class with a comment). javac `-Xlint:serial` and the SpotBugs `SE_*` rules check the declarations.
