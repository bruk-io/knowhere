# Adopting the checks in a Gradle build

Every snippet assumes the plugin's `checks/` folder was copied to `config/checks/` at the root of the build. The build file below was run with Gradle 8.14.3 (on JDK 21, compiling with a JDK 25 toolchain), the Gradle plugins `net.ltgt.errorprone` 4.3.0 and `com.github.spotbugs` 6.4.8, and the same tool versions as the Maven route.

## build.gradle.kts

```kotlin
import java.util.Properties
import net.ltgt.gradle.errorprone.errorprone

plugins {
    java
    pmd
    checkstyle
    id("com.github.spotbugs") version "6.4.8"
    id("net.ltgt.errorprone") version "4.3.0"
}

repositories { mavenCentral() }

val checks = rootProject.file("config/checks")
fun checkProperty(path: String, key: String): String =
    Properties().apply { checks.resolve(path).reader().use { load(it) } }.getProperty(key)

java { toolchain { languageVersion = JavaLanguageVersion.of(25) } }

dependencies {
    errorprone("com.google.errorprone:error_prone_core:2.53.0")
}

tasks.withType<JavaCompile>().configureEach {
    options.compilerArgs.add(checkProperty("javac/javac.properties", "javac.lint"))
    options.errorprone.errorproneArgs.addAll(
        checkProperty("errorprone/errorprone.properties", "errorprone.flags").trim().split(Regex("\\s+"))
    )
}

pmd {
    toolVersion = "7.30.0"                 // Gradle 8.14 defaults to PMD 6.55.0
    ruleSetFiles = files(checks.resolve("pmd/ruleset.xml"))
    ruleSets = listOf()                    // drop Gradle's default ruleset
}

checkstyle {
    toolVersion = "14.5.0"                 // Gradle 8.14 defaults to Checkstyle 9.3
    configFile = checks.resolve("checkstyle/checkstyle.xml")
    maxWarnings = 0                        // the config reports at severity warning
}

spotbugs {
    toolVersion = "4.10.5"
    effort = com.github.spotbugs.snom.Effort.MAX
    reportLevel = com.github.spotbugs.snom.Confidence.LOW
    excludeFilter = checks.resolve("spotbugs/exclude.xml")
}
```

`gradle check` runs every tool.

## What differs from Maven

- **Error Prone's JVM flags.** `net.ltgt.errorprone` handles the `--add-exports` and `--add-opens` options and the compile policy itself: the run above needed neither `errorprone/jvm.config` nor `-XDcompilePolicy=simple`.
- **Error Prone's flags.** The Gradle plugin builds the `-Xplugin:ErrorProne` argument; give it the flags, split on whitespace, as above. Do not also add `-Xplugin:ErrorProne` to `compilerArgs`.
- **PMD's language version.** Gradle passes no language version to PMD 7, and PMD then parses at the newest version it knows (27 for 7.30.0), which reads JDK 25 code correctly. There is nothing to set; the trap is the old default `toolVersion`, which cannot parse JDK 21-25 syntax. Gradle's `pmd.targetJdk` stops at 1.7 and only applies to PMD before 5.
- **Checkstyle severity.** The configuration reports at severity `warning`, and Gradle fails Checkstyle only on errors unless `maxWarnings = 0` is set, as above.
- **While adopting.** `ignoreFailures = true` in the `pmd`, `checkstyle` and `spotbugs` blocks (and no `maxWarnings`), and `options.errorprone.allErrorsAsWarnings = true` on the compile tasks, report without failing. Remove them once the findings are fixed.
- **Groovy DSL.** The same settings apply; load the properties with `new Properties()` and `file(...).withReader { props.load(it) }`.
