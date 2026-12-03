# Not built into an image yet. Like the entrypoint beside it, it assumes a Gradle build
# that writes build/libs/app.jar. Adjust both to the build you write, then build an image.
FROM eclipse-temurin:21-jdk AS build

WORKDIR /src
COPY . .
RUN ./gradlew bootJar

FROM eclipse-temurin:21-jre

WORKDIR /app
COPY --from=build /src/build/libs/app.jar build/libs/app.jar
COPY entrypoint ./
COPY scripts/lib.sh ./scripts/

ENTRYPOINT ["./entrypoint"]
CMD ["run"]
