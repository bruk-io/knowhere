---
description: Guides how Java data is serialized on JDK 25 - choosing a schema'd format over Java serialization, Jackson polymorphic JSON, Redis, cache and session serializers, deserialization filters, and records, enums and proxies for types that must stay `Serializable`. Load before writing, reviewing, debugging or advising on code that stores or sends objects, reads JSON into a type hierarchy, configures a cache or Redis template, or implements `Serializable`, even a small change. Without it Claude gets these wrong on JDK 25 - Jackson `Id.CLASS`, `Id.MINIMAL_CLASS` or default typing, which let the payload choose the class to build; leaving Spring Data Redis templates and caches on their JDK serialization default, or swapping in `GenericJackson2JsonRedisSerializer`, which enables default typing with no validator; an `ObjectInputStream` with no allow-list filter, or one whose list misses the JDK classes the stream really contains; trusting records to stop gadget chains (they keep invariants, not component types); writing `readObject` on a record, which is ignored; a `readResolve` singleton where an enum guarantees it; and `-Xlint:serial -Werror` before deciding what to do about exceptions.
---

# Serializing Java data on JDK 25

Covers Effective Java items 85 to 90, brought up to date for JDK 25 (the current LTS). The JDK has no replacement for Java serialization in 25; the rule is to keep it out of anything stored or crossing a trust boundary.

## Where to read

| Situation | Reference |
|---|---|
| Choosing a wire or storage format, Jackson `@JsonTypeInfo`, default typing, polymorphic JSON, Redis templates and caches, session stores, XStream, YAML, Kryo | [replacing-java-serialization.md](references/replacing-java-serialization.md) |
| Legacy code that still reads an `ObjectInputStream`, RMI or JMX; `jdk.serialFilter`, filter factories, building an allow-list | [filtering-object-streams.md](references/filtering-object-streams.md) |
| Whether to add `implements Serializable`, `serialVersionUID`, `@Serial`, `-Xlint:serial`, custom exceptions, a serializable singleton | [serializable-types.md](references/serializable-types.md) |
| A record's serial form, `writeObject` and `readObject`, validating deserialized state, evolving a stored form, `writeReplace` and `readResolve` proxies | [serial-forms-and-validation.md](references/serial-forms-and-validation.md) |

## The traps that matter most

- Store and send data in a schema'd format (JSON, Protobuf, Avro) where the reader names the type. Never call `readObject` on bytes you do not control.
- A payload that names a class is Java serialization in another form. In Jackson use `Id.NAME` with an explicit `@JsonSubTypes` list (on a sealed interface, its permitted records), never `Id.CLASS`, `Id.MINIMAL_CLASS`, default typing, or type info on `Object`. If stored data forces default typing, pass a `BasicPolymorphicTypeValidator` limited to your own packages.
- Spring Data Redis uses JDK serialization for `RedisTemplate` and `RedisCache` unless told otherwise, including Spring Boot's auto-configured `RedisTemplate<Object, Object>`. Set a JSON serializer bound to one type (`JacksonJsonRedisSerializer<T>` on 4.x, `Jackson2JsonRedisSerializer<T>` on 3.x). Not `GenericJackson2JsonRedisSerializer`.
- Every legacy `ObjectInputStream` gets an allow-list filter ending in `!*` with depth and size limits, plus a JVM-wide `jdk.serialFilter`. The filter sees JDK internals too (`java.util.CollSer` for a `List.copyOf`), so build the list from real streams. A stream's own filter replaces the JVM-wide one unless they are merged.
- Records deserialize through the canonical constructor, so validation and copies there cover the stream. Component values are read first, so gadget chains in component types still need filters. `readObject` and `writeObject` on a record are ignored.
- A class that is not a record but must be `Serializable` sends a private record in its place: `writeReplace` returns the record, the record's `readResolve` goes through the class's public factory, and the class's own `readObject` throws `InvalidObjectException`.
- A singleton that must survive deserialization is an enum; a `readResolve` method is the weaker substitute. A record cannot be a singleton: every read builds a new one.
- Enable `-Xlint:serial` as a warning. Decide on exceptions (`@SuppressWarnings("serial")` for ones never serialized) before `-Werror`. `@Serial` documents; javac does not reliably check it.

## Checking the result

ast-grep check ids: `jackson-polymorphic-typing`, `redis-jdk-serializer` (review hint), `new-object-input-stream`, `implements-serializable` (review trigger), `readobject-no-validation` (review trigger), `writereplace-without-readobject`.

Linter rules: javac `-Xlint:serial`; Error Prone `BanSerializableRead` (disabled by default, enable it by name); PMD `MissingSerialVersionUID`, `NonSerializableClass`; SpotBugs `SE_*` patterns and `SING_SINGLETON_IMPLEMENTS_SERIALIZABLE`; Find Security Bugs `OBJECT_DESERIALIZATION`. The launch configuration needs `jdk.serialFilter` wherever Java serialization is still read; check it in the build, not with ast-grep.

No check sees Spring Boot's auto-configured Redis template or a Redis cache with no configuration bean, and none judges whether a serial form is the logical state: review those by hand.
