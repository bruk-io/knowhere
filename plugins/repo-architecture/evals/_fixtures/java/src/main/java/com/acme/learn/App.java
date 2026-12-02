package com.acme.learn;

import java.util.List;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.core.env.StandardEnvironment;

/** The app: settings are checked before Spring starts, and only the data fetchers are found by scanning. */
@SpringBootApplication
public class App {

    public static void main(String[] args) {
        try {
            Settings.bind(Binder.get(new StandardEnvironment()));
        } catch (IllegalArgumentException problems) {
            System.err.println(problems.getMessage());
            System.exit(1);
        }
        if (List.of(args).contains("--check-config")) {
            System.out.println("configuration ok");
            return;
        }
        SpringApplication.run(App.class, args);
    }
}
