package com.acme.learn;

import com.acme.learn.infra.http.HttpProvider;
import com.acme.learn.infra.http.JdkHttpProvider;
import java.net.URI;
import java.util.Map;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.Environment;

/** Binds an implementation to every provider. Nothing else in the repository carries a binding. */
@Configuration
public class AppConfig {

    @Bean
    HttpProvider httpProvider(Environment environment) {
        return new JdkHttpProvider(Map.of(
                "courses", URI.create(environment.getRequiredProperty("http.targets.courses")),
                "enrolments", URI.create(environment.getRequiredProperty("http.targets.enrolments"))));
    }
}
