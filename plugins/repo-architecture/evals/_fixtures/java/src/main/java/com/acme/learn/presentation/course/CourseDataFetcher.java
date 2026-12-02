package com.acme.learn.presentation.course;

import com.acme.learn.domain.course.Course;
import com.acme.learn.infra.course.CourseData;
import com.acme.learn.infra.course.CourseRequests;
import com.acme.learn.infra.http.HttpProvider;
import com.netflix.graphql.dgs.DgsComponent;
import com.netflix.graphql.dgs.DgsQuery;
import com.netflix.graphql.dgs.InputArgument;

/** The platform's data fetcher for Query.course. */
@DgsComponent
public class CourseDataFetcher {

    private final HttpProvider http;

    public CourseDataFetcher(HttpProvider http) {
        this.http = http;
    }

    @DgsQuery
    public Course course(@InputArgument String id) {
        CourseData data = CourseRequests.parseCourse(http.send(CourseRequests.courseRequest(id)));
        return Course.of(data.id(), data.priceAmount(), data.currency(), data.endTime());
    }
}
