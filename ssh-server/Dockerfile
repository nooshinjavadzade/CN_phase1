FROM python:3.12-slim

RUN sed -i 's|http://deb.debian.org/debian-security|https://security.debian.org/debian-security|' /etc/apt/sources.list.d/debian.sources && \
    sed -i '/^URIs: http:\/\/deb.debian.org\/debian$/s|http://deb.debian.org/debian|https://mirror.famaserver.com/debian|' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && \
    apt-get install -y --no-install-recommends openssh-server && \
    rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash testuser && \
    echo "testuser:testpass" | chpasswd

RUN mkdir -p /run/sshd && ssh-keygen -A

RUN sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config

EXPOSE 22
CMD ["/usr/sbin/sshd", "-D", "-e"]