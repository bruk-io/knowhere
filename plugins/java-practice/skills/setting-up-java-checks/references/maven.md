# Adopting the checks in a Maven build

Every snippet assumes the plugin's `checks/` folder was copied to `config/checks/` at the root of the build, next to a `.mvn/` folder, and that this property is set in the root `pom.xml`:

```xml
<properties>
  <maven.compiler.release>25</maven.compiler.release>
  <checks.dir>${maven.multiModuleProjectDirectory}/config/checks</checks.dir>
</properties>
```

`maven.multiModuleProjectDirectory` is the folder that holds `.mvn/`, so every module of a multi-module build reads the same files. Put the plugin configuration in the root `pom.xml` (or its `pluginManagement` plus a `plugins` entry in each module).

Versions below are the ones the plugin's tests run: maven-compiler-plugin 3.16.0, Error Prone 2.53.0, maven-pmd-plugin 3.28.0 with PMD 7.30.0, maven-checkstyle-plugin 3.6.0 with Checkstyle 14.5.0, spotbugs-maven-plugin 4.10.5.0 with SpotBugs 4.10.5, properties-maven-plugin 1.2.1.

## javac and Error Prone

Error Prone runs inside javac. Maven runs javac in its own JVM by default, so the module flags Error Prone needs go in `.mvn/jvm.config`:

```sh
mkdir -p .mvn && cp config/checks/errorprone/jvm.config .mvn/jvm.config
```

If `.mvn/jvm.config` already exists, append the lines. The file takes no comments.

The lint option and the Error Prone flags live in `.properties` files, which `properties-maven-plugin` reads before the compile:

```xml
<plugin>
  <groupId>org.codehaus.mojo</groupId>
  <artifactId>properties-maven-plugin</artifactId>
  <version>1.2.1</version>
  <executions>
    <execution>
      <id>read-check-flags</id>
      <phase>initialize</phase>
      <goals>
        <goal>read-project-properties</goal>
      </goals>
      <configuration>
        <files>
          <file>${checks.dir}/javac/javac.properties</file>
          <file>${checks.dir}/errorprone/errorprone.properties</file>
        </files>
      </configuration>
    </execution>
  </executions>
</plugin>

<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-compiler-plugin</artifactId>
  <version>3.16.0</version>
  <configuration>
    <compilerArgs>
      <arg>${javac.lint}</arg>
      <arg>-XDcompilePolicy=simple</arg>
      <arg>--should-stop=ifError=FLOW</arg>
      <arg>-Xplugin:ErrorProne ${errorprone.flags}</arg>
    </compilerArgs>
    <annotationProcessorPaths>
      <path>
        <groupId>com.google.errorprone</groupId>
        <artifactId>error_prone_core</artifactId>
        <version>2.53.0</version>
      </path>
      <!-- Keep the repository's other processors (Lombok, MapStruct) in this list. -->
    </annotationProcessorPaths>
  </configuration>
</plugin>
```

- Do not define `javac.lint` or `errorprone.flags` in the pom. A property the pom defines wins over the file, and the file then changes nothing.
- `-Xplugin:ErrorProne ${errorprone.flags}` must stay one `<arg>`. Error Prone reads its flags only from inside that argument.
- Error Prone ERROR-level checks fail the compile. While adopting, add `-XepAllErrorsAsWarnings` inside the same argument, and take it out once the errors are fixed.
- With `<fork>true</fork>`, `.mvn/jvm.config` does not reach javac. Pass each line of `jvm.config` as `<arg>-J<line></arg>` instead, for example `<arg>-J--add-exports=jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED</arg>`. The plugin's tests run this way.
- A javac argument file (`<arg>@file</arg>`) fails in a forked compile with "invalid flag", because the compiler plugin already passes its arguments through one. That is why the flags are properties.
- In a non-forked compile Maven prints javac lint warnings without their `[key]`; the Error Prone check name still shows.

## PMD

```xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-pmd-plugin</artifactId>
  <version>3.28.0</version>
  <dependencies>
    <!-- The plugin bundles PMD 7.17.0; several rules in the ruleset are newer. -->
    <dependency>
      <groupId>net.sourceforge.pmd</groupId>
      <artifactId>pmd-core</artifactId>
      <version>7.30.0</version>
    </dependency>
    <dependency>
      <groupId>net.sourceforge.pmd</groupId>
      <artifactId>pmd-java</artifactId>
      <version>7.30.0</version>
    </dependency>
    <dependency>
      <groupId>net.sourceforge.pmd</groupId>
      <artifactId>pmd-javascript</artifactId>
      <version>7.30.0</version>
    </dependency>
    <dependency>
      <groupId>net.sourceforge.pmd</groupId>
      <artifactId>pmd-jsp</artifactId>
      <version>7.30.0</version>
    </dependency>
  </dependencies>
  <configuration>
    <rulesets>
      <ruleset>${checks.dir}/pmd/ruleset.xml</ruleset>
    </rulesets>
    <targetJdk>25</targetJdk>
    <printFailingErrors>true</printFailingErrors>
  </configuration>
  <executions>
    <execution>
      <goals>
        <goal>check</goal>
      </goals>
    </execution>
  </executions>
</plugin>
```

`<targetJdk>25</targetJdk>` is not optional. At a lower level PMD cannot parse `_`, statements before `super(...)` or compact source files, and the plugin skips such files without failing. The ruleset cannot set the level itself.

Override all four PMD modules the plugin depends on, as its documentation on upgrading PMD does, so that no module stays at 7.17.0.

## Checkstyle

```xml
<plugin>
  <groupId>org.apache.maven.plugins</groupId>
  <artifactId>maven-checkstyle-plugin</artifactId>
  <version>3.6.0</version>
  <dependencies>
    <!-- The plugin bundles Checkstyle 9.3, which predates unnamed variables. -->
    <dependency>
      <groupId>com.puppycrawl.tools</groupId>
      <artifactId>checkstyle</artifactId>
      <version>14.5.0</version>
    </dependency>
  </dependencies>
  <configuration>
    <configLocation>${checks.dir}/checkstyle/checkstyle.xml</configLocation>
    <consoleOutput>true</consoleOutput>
    <!-- The config reports at severity warning; this makes warnings fail the check. -->
    <violationSeverity>warning</violationSeverity>
  </configuration>
  <executions>
    <execution>
      <goals>
        <goal>check</goal>
      </goals>
    </execution>
  </executions>
</plugin>
```

If the repository already has a Checkstyle configuration for its style guide, keep one file: copy the modules from `checkstyle.xml` into it, with their comments, instead of running two configurations.

## SpotBugs

```xml
<plugin>
  <groupId>com.github.spotbugs</groupId>
  <artifactId>spotbugs-maven-plugin</artifactId>
  <version>4.10.5.0</version>
  <dependencies>
    <dependency>
      <groupId>com.github.spotbugs</groupId>
      <artifactId>spotbugs</artifactId>
      <version>4.10.5</version>
    </dependency>
  </dependencies>
  <configuration>
    <effort>Max</effort>
    <threshold>Low</threshold>
    <excludeFilterFile>${checks.dir}/spotbugs/exclude.xml</excludeFilterFile>
  </configuration>
  <executions>
    <execution>
      <goals>
        <goal>check</goal>
      </goals>
    </execution>
  </executions>
</plugin>
```

`threshold` Low is what the plugin's tests run. At Medium, SpotBugs drops low-priority findings, among them `SE_NO_SERIALVERSIONID`.

## Running it

`mvn verify` runs every check. To see findings without failing the build while adopting, set `failOnViolation` false on the PMD and Checkstyle plugins and `failOnError` false on SpotBugs, then remove those settings once the findings are fixed.
