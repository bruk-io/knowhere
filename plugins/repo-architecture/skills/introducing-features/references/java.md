# Introducing features in Java

Add two ArchUnit rules beside the ones the repository already has, with the repository's own base package in place of `com.acme.learn`. Each ends with its reason, so a failure says which rule was broken.

```java
static final ArchRule featuresAreIndependent =
        slices().matching("com.acme.learn.features.(*)..").should().notDependOnEachOther()
                .because("a feature imports nothing from a peer (rule 1)");

static final ArchRule platformIgnoresFeatures =
        noClasses().that().resideInAnyPackage(
                        "com.acme.learn.domain..", "com.acme.learn.infra..", "com.acme.learn.presentation..")
                .should().dependOnClassesThat().resideInAPackage("com.acme.learn.features..")
                .because("the platform never imports a feature (rule 1)");
```

`slices` comes from `com.tngtech.archunit.library.dependencies.SlicesRuleDefinition`. The rules for domain and infra are written with `..domain..` and `..infra..`, so they already reach inside a feature.

Both rules were run against an example with two features, and both held.
