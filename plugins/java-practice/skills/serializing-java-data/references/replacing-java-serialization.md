# On JDK 25 the reader names the type; a payload that names a class is the same flaw

Item 85 on JDK 25: what to use for storage and the wire, and where Java serialization hides in a 2026 codebase. Legacy streams that cannot go yet are in [filtering-object-streams.md](filtering-object-streams.md).

## Practice

- Store and send data in a format with an explicit schema: JSON, Protobuf, Avro or similar. The reader names the type it expects; the bytes never choose a class.
- Never call `ObjectInputStream.readObject` on bytes you do not fully control.
- The same flaw exists in any format whose payload names the class to build: Jackson default typing or class-name type ids, XStream, YAML global tags, Kryo without class registration. Treat them as Java serialization.
- Most exposure now comes from framework defaults and JSON typing, not from hand-written `ObjectInputStream` code. Set every framework serializer explicitly.

There is no replacement in the JDK. OpenJDK's "marshalling" work (data-oriented serialization) is exploratory, with no JEP and nothing shipped or previewed in 25.

## Jackson: logical type names on a closed list, never class names or default typing

A plain `ObjectMapper` has default typing off. Keep it off, and never let the payload name the class.

- For a closed set of subtypes, use `@JsonTypeInfo(use = JsonTypeInfo.Id.NAME)` with an explicit `@JsonSubTypes` list. On a sealed interface, list exactly its permitted records.
- Never use `Id.CLASS` or `Id.MINIMAL_CLASS`. They read a class name from the JSON, so any class on the class path that fits the declared type can be built, and renaming a class breaks stored data.
- Never put type information on `Object`, `Serializable` or another catch-all base type.
- If stored data forces default typing, pass a `BasicPolymorphicTypeValidator` that allows only your own package prefix, never `LaissezFaireSubTypeValidator`. The old `enableDefaultTyping` methods are deprecated (Jackson 2.10 added `activateDefaultTyping` with a validator), and Jackson stopped accepting new default-typing gadget CVEs after 2021, so a deny-list fix will not come.
- Jackson 3 (`tools.jackson` packages) builds immutable mappers through `JsonMapper.builder()`, keeps `activateDefaultTyping` there, and no longer makes `LaissezFaireSubTypeValidator` public. Annotations stay in `com.fasterxml.jackson.annotation`.

```java
import com.fasterxml.jackson.annotation.JsonSubTypes;
import com.fasterxml.jackson.annotation.JsonTypeInfo;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.jsontype.BasicPolymorphicTypeValidator;
import com.fasterxml.jackson.databind.json.JsonMapper;

public final class JsonTyping {
    // avoid: the JSON names the class Jackson builds
    record Envelope(@JsonTypeInfo(use = JsonTypeInfo.Id.CLASS) Object payload) {}

    // prefer: logical names and a closed list of subtypes
    @JsonTypeInfo(use = JsonTypeInfo.Id.NAME, property = "type")
    @JsonSubTypes({
        @JsonSubTypes.Type(value = Card.class, name = "card"),
        @JsonSubTypes.Type(value = Transfer.class, name = "transfer")})
    sealed interface Payment permits Card, Transfer {}
    record Card(String last4) implements Payment {}
    record Transfer(String iban) implements Payment {}

    // prefer, when there is no polymorphism: the caller names the type
    record Order(String id, int qty) {}

    // only where stored data forces default typing: an allow-list of your own packages
    static ObjectMapper legacyMapper() {
        var validator = BasicPolymorphicTypeValidator.builder()
            .allowIfSubType("com.example.orders.")
            .build();
        // allow-list validator above, so the check is suppressed on purpose
        // ast-grep-ignore: jackson-polymorphic-typing
        return JsonMapper.builder()
            .activateDefaultTyping(validator, ObjectMapper.DefaultTyping.NON_FINAL)
            .build();
    }

    public static void main(String[] args) throws Exception {
        var mapper = new ObjectMapper();
        Envelope e = mapper.readValue(
            "{\"payload\":[\"java.util.ArrayList\",[\"x\"]]}", Envelope.class);
        System.out.println("Id.CLASS built: " + e.payload().getClass().getName());

        String json = mapper.writeValueAsString(new Card("4242"));
        System.out.println(json + " -> " + mapper.readValue(json, Payment.class));
        try {
            mapper.readValue("{\"type\":\"java.util.ArrayList\"}", Payment.class);
        } catch (Exception ex) {
            System.out.println("unknown name rejected: " + ex.getClass().getSimpleName());
        }
        System.out.println(mapper.readValue("{\"id\":\"o-1\",\"qty\":2}", Order.class));
    }
}
```

On Jackson 2.19 and JDK 25 this prints that `Id.CLASS` built a `java.util.ArrayList` because the JSON said so, that `Card` round-trips as `{"type":"card","last4":"4242"}`, and that a class name in the `type` property is rejected with `InvalidTypeIdException`.

## Spring Data Redis uses JDK serialization for templates and caches unless told otherwise

Spring Data Redis uses `JdkSerializationRedisSerializer` for `RedisTemplate` and `RedisCache` unless told otherwise, and its docs warn of remote code execution. Spring Boot's auto-configured `RedisTemplate<Object, Object>`, and a Redis cache with no `RedisCacheConfiguration` bean, both read Java-serialized bytes from Redis.

- Use a JSON serializer bound to one value type: `JacksonJsonRedisSerializer<T>` on Spring Data Redis 4 (Jackson 3), `Jackson2JsonRedisSerializer<T>` on 3.x. Or use `StringRedisTemplate`.
- Avoid `GenericJackson2JsonRedisSerializer`: it turns on Jackson default typing with no validator, which swaps one gadget-chain risk for another. Its Jackson 3 successor, `GenericJacksonJsonRedisSerializer`, leaves default typing off unless you enable it on its builder.
- Session stores and distributed caches follow the same rule: a shared store is untrusted input once a second service, or an attacker who reaches the store, can write to it. Unverified: Spring Session's default Redis serializer was not checked against its docs.

```java
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.serializer.Jackson2JsonRedisSerializer;
import org.springframework.data.redis.serializer.RedisSerializationContext.SerializationPair;
import org.springframework.data.redis.serializer.RedisSerializer;

// Spring Data Redis 3.x (Jackson 2). On 4.x the class is JacksonJsonRedisSerializer, same constructor.
@Configuration
class RedisConfig {
    record Order(String id, int qty) {}

    @Bean
    RedisTemplate<String, Order> orderTemplate(RedisConnectionFactory factory) {
        var json = new Jackson2JsonRedisSerializer<>(Order.class);   // bound to one type
        var template = new RedisTemplate<String, Order>();
        template.setConnectionFactory(factory);
        template.setKeySerializer(RedisSerializer.string());
        template.setValueSerializer(json);
        template.setHashKeySerializer(RedisSerializer.string());
        template.setHashValueSerializer(json);
        return template;
    }

    // replaces the cache default, which is JDK serialization
    @Bean
    RedisCacheConfiguration cacheConfiguration() {
        return RedisCacheConfiguration.defaultCacheConfig()
            .serializeValuesWith(SerializationPair.fromSerializer(
                new Jackson2JsonRedisSerializer<>(Order.class)));
    }
}
```

Compiled against Spring Data Redis 3.5.3 and, with the 4.x class name, 4.0.0.

## Enforcement

- `jackson-polymorphic-typing`: `activateDefaultTyping`, `enableDefaultTyping`, `setDefaultTyping` and `@JsonTypeInfo(use = Id.CLASS or MINIMAL_CLASS)`. It also fires on default typing that already has a narrow allow-list validator, which is the accepted form for legacy stored data: suppress with `// ast-grep-ignore: jackson-polymorphic-typing` on the line above and a comment naming the validator.
- `redis-jdk-serializer` (review hint): `new JdkSerializationRedisSerializer`, `RedisSerializer.java()`, `defaultCacheConfig()` with no `serializeValuesWith`, and a `RedisTemplate` built without a value and hash-value serializer. It cannot see Spring Boot's auto-configured template or a cache with no configuration bean: check those by hand when `spring.cache.type=redis` is set or a `RedisTemplate<Object, Object>` is injected.
- `new-object-input-stream`: `new ObjectInputStream(...)` in a method that never sets a filter.
- Error Prone `BanSerializableRead` is disabled by default (2.53.0); enable it by name. Find Security Bugs `OBJECT_DESERIALIZATION` flags `readObject` use. PMD and Checkstyle have no rule for `ObjectInputStream`.
- Judgement: choosing the replacement format.
