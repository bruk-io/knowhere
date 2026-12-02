package com.acme.learn;

import com.acme.learn.infra.http.HttpProvider;
import com.acme.learn.infra.http.JdkHttpProvider;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.Environment;

/** Binds an implementation to every provider. Nothing else in the repository carries a binding. */
@Configuration
public class AppConfig {

    @Bean
    Settings settings(Environment environment) {
        return Settings.bind(Binder.get(environment));
    }

    @Bean
    HttpProvider httpProvider(Settings settings) {
        return new JdkHttpProvider(settings.http().targets());
    }
}
