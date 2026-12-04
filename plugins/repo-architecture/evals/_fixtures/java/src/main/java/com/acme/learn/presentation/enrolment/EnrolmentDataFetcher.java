package com.acme.learn.presentation.enrolment;

import com.acme.learn.domain.course.Course;
import com.acme.learn.domain.enrolment.EnrolmentDecision;
import com.acme.learn.domain.enrolment.Enrolments;
import com.acme.learn.infra.course.CourseData;
import com.acme.learn.infra.course.CourseRequests;
import com.acme.learn.infra.enrolment.EnrolmentRequests;
import com.acme.learn.infra.http.HttpProvider;
import com.netflix.graphql.dgs.DgsComponent;
import com.netflix.graphql.dgs.DgsMutation;
import com.netflix.graphql.dgs.InputArgument;

/** The data fetcher for Mutation.enrol: fetch the course, decide, and enrol when the decision says so. */
@DgsComponent
public class EnrolmentDataFetcher {

    private final HttpProvider http;

    public EnrolmentDataFetcher(HttpProvider http) {
        this.http = http;
    }

    @DgsMutation
    public EnrolResult enrol(@InputArgument String courseId) {
        CourseData data = CourseRequests.parseCourse(http.send(CourseRequests.courseRequest(courseId)));
        Course course = Course.of(data.id(), data.priceAmount(), data.currency(), data.endTime());
        EnrolmentDecision decision = Enrolments.decide(course);
        if (decision instanceof EnrolmentDecision.Enrol enrol) {
            http.send(EnrolmentRequests.enrolRequest(enrol.courseId()));
        }
        return EnrolResult.from(decision);
    }
}
