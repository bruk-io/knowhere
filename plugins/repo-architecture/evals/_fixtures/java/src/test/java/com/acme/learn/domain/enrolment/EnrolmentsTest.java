package com.acme.learn.domain.enrolment;

import static org.assertj.core.api.Assertions.assertThat;

import com.acme.learn.domain.course.Course;
import java.time.Instant;
import org.junit.jupiter.api.Test;

class EnrolmentsTest {

    private static final Instant END = Instant.parse("2026-12-01T12:00:00Z");

    @Test
    void aPaidCourseCanBeEnrolledIn() {
        assertThat(Enrolments.decide(new Course("1", 1999, END)))
                .isEqualTo(new EnrolmentDecision.Enrol("1"));
    }

    @Test
    void aFreeCourseNeedsNoEnrolment() {
        assertThat(Enrolments.decide(new Course("1", 0, END)))
                .isEqualTo(new EnrolmentDecision.Refused("free courses need no enrolment"));
    }
}
