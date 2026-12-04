/*
 * LD_PRELOAD library that keeps Termius offline apart from its SSH connection.
 *
 * Termius (and the Chromium inside it) contacts its backend, Sentry and Google at random times: DNS over HTTPS probes,
 * IPv6 reachability probes, mDNS. A traced run (SSH-State-Learner's --observe) would see these as socket activity in
 * random steps. connect(), sendto(), sendmsg() and bind() on IPv4/IPv6 sockets fail with ENETUNREACH (EADDRNOTAVAIL for
 * bind) before reaching the kernel unless the address is loopback, the unspecified address (bind only) or one of the
 * addresses in TERMIUS_ALLOWED_ADDRESSES (comma separated, set by the driver to the SSH server's addresses). Other
 * address families (Unix sockets for X11, D-Bus, the keyring) are not touched.
 */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>

#define MAX_ALLOWED 32

static struct in6_addr allowed[MAX_ALLOWED]; /* IPv4 as v4-mapped */
static int allowed_count = -1;

static void load_allowed(void) {
    if (allowed_count >= 0) return;
    allowed_count = 0;
    const char *env = getenv("TERMIUS_ALLOWED_ADDRESSES");
    if (!env) return;
    char buffer[2048];
    strncpy(buffer, env, sizeof(buffer) - 1);
    buffer[sizeof(buffer) - 1] = 0;
    char *save = NULL;
    for (char *token = strtok_r(buffer, ",", &save); token && allowed_count < MAX_ALLOWED;
         token = strtok_r(NULL, ",", &save)) {
        struct in_addr v4;
        if (inet_pton(AF_INET, token, &v4) == 1) {
            memset(&allowed[allowed_count], 0, sizeof(struct in6_addr));
            allowed[allowed_count].s6_addr[10] = 0xff;
            allowed[allowed_count].s6_addr[11] = 0xff;
            memcpy(&allowed[allowed_count].s6_addr[12], &v4, 4);
            allowed_count++;
        } else if (inet_pton(AF_INET6, token, &allowed[allowed_count]) == 1) {
            allowed_count++;
        }
    }
}

/* Whether a socket may use [address]: 1 yes, 0 no, -1 not an internet address (always allowed). */
static int permitted(const struct sockaddr *address, socklen_t length, int binding) {
    if (!address) return -1;
    struct in6_addr mapped;
    if (address->sa_family == AF_INET && length >= (socklen_t) sizeof(struct sockaddr_in)) {
        const struct in_addr *v4 = &((const struct sockaddr_in *) address)->sin_addr;
        uint32_t host = ntohl(v4->s_addr);
        if ((host >> 24) == 127) return 1;
        if (binding && host == INADDR_ANY) return 1;
        memset(&mapped, 0, sizeof(mapped));
        mapped.s6_addr[10] = 0xff;
        mapped.s6_addr[11] = 0xff;
        memcpy(&mapped.s6_addr[12], v4, 4);
    } else if (address->sa_family == AF_INET6 && length >= (socklen_t) sizeof(struct sockaddr_in6)) {
        mapped = ((const struct sockaddr_in6 *) address)->sin6_addr;
        if (IN6_IS_ADDR_LOOPBACK(&mapped)) return 1;
        if (binding && IN6_IS_ADDR_UNSPECIFIED(&mapped)) return 1;
        if (IN6_IS_ADDR_V4MAPPED(&mapped) && mapped.s6_addr[12] == 127) return 1;
    } else {
        return -1;
    }
    load_allowed();
    for (int i = 0; i < allowed_count; i++) {
        if (memcmp(&allowed[i], &mapped, sizeof(mapped)) == 0) return 1;
    }
    return 0;
}

int connect(int fd, const struct sockaddr *address, socklen_t length) {
    static int (*real)(int, const struct sockaddr *, socklen_t);
    if (!real) real = dlsym(RTLD_NEXT, "connect");
    if (permitted(address, length, 0) == 0) {
        errno = ENETUNREACH;
        return -1;
    }
    return real(fd, address, length);
}

int bind(int fd, const struct sockaddr *address, socklen_t length) {
    static int (*real)(int, const struct sockaddr *, socklen_t);
    if (!real) real = dlsym(RTLD_NEXT, "bind");
    if (permitted(address, length, 1) == 0) {
        errno = EADDRNOTAVAIL;
        return -1;
    }
    return real(fd, address, length);
}

ssize_t sendto(int fd, const void *data, size_t size, int flags, const struct sockaddr *address, socklen_t length) {
    static ssize_t (*real)(int, const void *, size_t, int, const struct sockaddr *, socklen_t);
    if (!real) real = dlsym(RTLD_NEXT, "sendto");
    if (address && permitted(address, length, 0) == 0) {
        errno = ENETUNREACH;
        return -1;
    }
    return real(fd, data, size, flags, address, length);
}

ssize_t sendmsg(int fd, const struct msghdr *message, int flags) {
    static ssize_t (*real)(int, const struct msghdr *, int);
    if (!real) real = dlsym(RTLD_NEXT, "sendmsg");
    if (message && message->msg_name && permitted(message->msg_name, message->msg_namelen, 0) == 0) {
        errno = ENETUNREACH;
        return -1;
    }
    return real(fd, message, flags);
}
