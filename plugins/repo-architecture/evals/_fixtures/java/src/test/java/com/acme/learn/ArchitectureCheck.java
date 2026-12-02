package com.acme.learn;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.fields;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.core.domain.JavaAccess;
import com.tngtech.archunit.core.domain.JavaClass;
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchCondition;
import com.tngtech.archunit.lang.ArchRule;
import com.tngtech.archunit.lang.ConditionEvents;
import com.tngtech.archunit.lang.SimpleConditionEvent;
import java.util.Map;
import java.util.Set;

/** The repository's rules, numbered as the architecture document numbers them. Each failure gives its reason. */
@AnalyzeClasses(packages = "com.acme.learn", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureCheck {

    private static final Map<String, Set<String>> IMPURE = Map.of(
            "java.lang.System", Set.of(
                    "currentTimeMillis", "nanoTime", "getenv", "getProperty", "getProperties", "out", "err", "in"),
            "java.lang.Math", Set.of("random"),
            "java.util.UUID", Set.of("randomUUID"),
            "java.time.Clock", Set.of("systemUTC", "systemDefaultZone"),
            "java.util.Random", Set.of("<init>"),
            "java.security.SecureRandom", Set.of("<init>", "getInstance", "getInstanceStrong"),
            "java.util.concurrent.ThreadLocalRandom", Set.of("current"),
            "java.util.random.RandomGenerator", Set.of("getDefault", "of"));

    @ArchTest
    static final ArchRule domain_never_imports_infra_or_presentation = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat().resideInAnyPackage("..infra..", "..presentation..")
            .because("domain decides from plain values; the data fetcher hands them over (rule 3)");

    @ArchTest
    static final ArchRule infra_never_imports_domain_or_presentation = noClasses()
            .that().resideInAPackage("..infra..")
            .should().dependOnClassesThat().resideInAnyPackage("..domain..", "..presentation..")
            .because("infra speaks the service's terms and knows nothing of the business (rule 3)");

    @ArchTest
    static final ArchRule infra_uses_no_framework = noClasses()
            .that().resideInAPackage("..infra..")
            .should().dependOnClassesThat().resideInAnyPackage("org.springframework..", "com.netflix.graphql..")
            .because("infra reaches a source with the JDK and plain libraries, and declares its settings as a plain "
                    + "record the app binds and hands over (rule 5)");

    @ArchTest
    static final ArchRule domain_uses_only_domain_and_the_jdk = classes()
            .that().resideInAPackage("..domain..")
            .should().onlyDependOnClassesThat().resideInAnyPackage("..domain..", "java..")
            .because("pure code performs nothing, and a library in domain is a way to perform (rule 4)");

    @ArchTest
    static final ArchRule domain_fields_are_final = fields()
            .that().areDeclaredInClassesThat().resideInAPackage("..domain..")
            .should().beFinal()
            .because("a decision returns a new value and changes none (rule 4)");

    @ArchTest
    static final ArchRule pure_code_reads_nothing_but_its_inputs = classes()
            .that().resideInAnyPackage("..domain..", "..presentation..")
            .should(new ArchCondition<JavaClass>("not read the clock, randomness, the console or the environment") {
                @Override
                public void check(JavaClass origin, ConditionEvents events) {
                    for (JavaAccess<?> access : origin.getAccessesFromSelf()) {
                        String owner = access.getTargetOwner().getName();
                        String member = access.getTarget().getName();
                        if ((owner.startsWith("java.time.") && member.equals("now"))
                                || IMPURE.getOrDefault(owner, Set.of()).contains(member)) {
                            events.add(SimpleConditionEvent.violated(access, access.getDescription()));
                        }
                    }
                }
            })
            .because("a provider in infra reads the time, randomness or a setting, and the data fetcher passes "
                    + "the value down (rule 4)");

    @ArchTest
    static final ArchRule data_fetchers_are_presentation = classes()
            .that().areAnnotatedWith("com.netflix.graphql.dgs.DgsComponent")
            .should().resideInAPackage("..presentation..")
            .because("a data fetcher orders the calls for one request and shapes the answer (rule 5)");

    @ArchTest
    static final ArchRule only_the_app_binds = noClasses()
            .that().doNotHaveFullyQualifiedName("com.acme.learn.AppConfig")
            .and().doNotHaveFullyQualifiedName("com.acme.learn.App")
            .should().beAnnotatedWith("org.springframework.context.annotation.Configuration")
            .orShould().beAnnotatedWith("org.springframework.stereotype.Component")
            .orShould().beAnnotatedWith("org.springframework.stereotype.Service")
            .because("the app binds every implementation, so scanning finds data fetchers and nothing else (rule 5)");
}
