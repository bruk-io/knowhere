package com.acme.learn.domain.enrolment;

import com.acme.learn.domain.course.Course;

/** Decides whether a learner may enrol in a course. */
public final class Enrolments {

    private Enrolments() {}

    public static EnrolmentDecision decide(Course course) {
        if (course.priceCents() == 0) {
            return new EnrolmentDecision.Refused("free courses need no enrolment");
        }
        return new EnrolmentDecision.Enrol(course.id());
    }
}
