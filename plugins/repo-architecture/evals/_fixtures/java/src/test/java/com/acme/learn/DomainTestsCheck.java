package com.acme.learn;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

/** The tests of domain hand in plain values. This reads only the tests, which every other rule leaves out. */
@AnalyzeClasses(packages = "com.acme.learn", importOptions = ImportOption.OnlyIncludeTests.class)
class DomainTestsCheck {

    @ArchTest
    static final ArchRule domain_tests_use_no_mock = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat().resideInAnyPackage("org.mockito..", "org.easymock..", "mockit..")
            .because("a mock in a domain test means something that performs is still inside domain (rule 4)")
            .allowEmptyShould(true);
}
