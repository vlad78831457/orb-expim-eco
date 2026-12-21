FROM alpine:3.22
RUN apk add --no-cache bash curl git coreutils
# babashka — проверка схемы узлов think/ (tools/status.clj).
RUN curl -fsSL https://raw.githubusercontent.com/babashka/babashka/master/install | bash -s -- --static
ENV HOME=/tmp
WORKDIR /repo
