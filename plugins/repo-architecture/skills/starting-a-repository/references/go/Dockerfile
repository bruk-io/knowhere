# Not built into an image yet: build one from this before relying on it.
FROM golang:1.24 AS build

WORKDIR /src
COPY go.mod go.sum* ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /out/app .

FROM debian:bookworm-slim

# The app calls other services over HTTPS, which needs the certificate bundle.
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# The entrypoint runs the binary named app when it is there, and falls back to the source in a checkout.
COPY --from=build /out/app ./app
COPY entrypoint ./
COPY scripts/lib.sh ./scripts/

ENTRYPOINT ["./entrypoint"]
CMD ["run"]
