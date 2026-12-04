"""The course card feature's resolver for Course.courseCard."""

from ariadne import ObjectType

from domain.course import Course
from features.course_card.domain.config import CourseCardConfig
from features.course_card.presentation.card import CourseCard, to_card
from infra.clock import Clock


def course_card_resolvers(clock: Clock, config: CourseCardConfig) -> ObjectType:
    """Build the resolvers the feature adds to Course. The app passes in what they need."""
    course_type = ObjectType("Course")

    def resolve_course_card(parent: Course, _info: object) -> CourseCard:
        return to_card(parent, clock.now(), config)

    course_type.set_field("courseCard", resolve_course_card)
    return course_type
