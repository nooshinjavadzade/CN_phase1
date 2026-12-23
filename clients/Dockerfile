FROM python:3.12-slim

RUN sed -i 's|http://deb.debian.org/debian-security|https://security.debian.org/debian-security|' /etc/apt/sources.list.d/debian.sources && \
    sed -i '/^URIs: http:\/\/deb.debian.org\/debian$/s|http://deb.debian.org/debian|https://mirror.famaserver.com/debian|' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && \
    apt-get install -y --no-install-recommends openssh-client curl && \
    rm -rf /var/lib/apt/lists/*

CMD ["sleep", "infinity"]