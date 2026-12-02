# Termius desktop (Electron, SSH through Termius' own libssh2 fork in libtermius), automated: Xvfb, a D-Bus session
# and a keyring, driven through the DevTools protocol by termius_driver.py. No Termius account is needed.
FROM debian:trixie-slim AS offline-shim
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
COPY offline.c /src/offline.c
RUN gcc -O2 -Wall -Werror -shared -fPIC -o /src/termius-offline.so /src/offline.c -ldl

FROM debian:trixie-slim AS termius-client-automated
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Termius only publishes its latest release (https://www.termius.com/download/linux/Termius.deb). A
# debs/Termius-${VERSION}.deb in the build context is used instead if present, so a version can be rebuilt later;
# the build fails if the package is not ${VERSION}.
ARG VERSION
ARG TERMIUS_URL=https://www.termius.com/download/linux/Termius.deb
COPY debs/ /tmp/debs/
RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates curl && \
    deb="/tmp/debs/Termius-${VERSION}.deb" && \
    if [ ! -f "${deb}" ]; then curl -fsSL -o "${deb}" "${TERMIUS_URL}"; fi && \
    actual="$(dpkg-deb -f "${deb}" Version)" && \
    if [ "${actual}" != "${VERSION}" ]; then \
        echo "Termius package is ${actual}, not ${VERSION}: put Termius-${VERSION}.deb into debs/ or bump VERSION" >&2; \
        exit 1; \
    fi && \
    apt-get install -y --no-install-recommends "${deb}" \
        xvfb xauth dbus dbus-x11 gnome-keyring libasound2t64 libgbm1 fonts-dejavu-core \
        python3 python3-websocket && \
    apt-get purge -y curl && apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/* /tmp/debs

COPY termius_driver.py /usr/local/lib/termius/termius_driver.py
COPY termius-client /usr/local/bin/termius-client
COPY --from=offline-shim /src/termius-offline.so /usr/local/lib/termius/termius-offline.so
# Offline apart from the SSH server: host names resolve from /etc/hosts only, termius-offline.so (offline.c) refuses
# other internet addresses, see APP_FLAGS in termius_driver.py
RUN chmod 755 /usr/local/bin/termius-client && mkdir -p /root/.ssh && chmod 700 /root/.ssh && \
    sed -i -E 's/^hosts:.*/hosts:          files/' /etc/nsswitch.conf && grep -q '^hosts: *files$' /etc/nsswitch.conf

LABEL ssh.implementation.name="termius" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["/usr/local/bin/termius-client"]
