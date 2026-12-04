package com.acme.learn.domain.enrolment;

/** Whether a learner may enrol in a course, and if not, why. */
public sealed interface EnrolmentDecision {

    /** Enrol the learner in this course. */
    record Enrol(String courseId) implements EnrolmentDecision {}

    /** Do not enrol them, for this reason. */
    record Refused(String reason) implements EnrolmentDecision {}
}
