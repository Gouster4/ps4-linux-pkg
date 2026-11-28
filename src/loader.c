#include <stdint.h>

/*
 * PS4 userland loader for GoldHEN BinLoader (127.0.0.1:9090).
 * Note: For full runtime compatibility on PS4 retail/devkit userland, link against
 * OpenOrbis / libkernel stubs and CRT startup so Orbis dynamic segments and
 * module imports are populated properly.
 */

struct sockaddr_in_bsd {
    uint8_t sin_len;
    uint8_t sin_family;
    uint16_t sin_port;
    uint32_t sin_addr;
    uint8_t sin_zero[8];
};

static long bsd_syscall(long num, long a1, long a2, long a3) {
    long ret;
    unsigned char cf;
    register long r10 __asm__("r10") = a3;
    __asm__ volatile(
        "syscall; setc %1"
        : "=a"(ret), "=qm"(cf)
        : "a"(num), "D"(a1), "S"(a2), "d"(r10), "r"(r10)
        : "rcx", "r11", "memory"
    );
    return cf ? -ret : ret;
}

void _start(void) {
    const char path[] = "/app0/payload.bin";
    long fd = bsd_syscall(5, (long)path, 0, 0);
    long s = bsd_syscall(97, 2, 1, 0);
    struct sockaddr_in_bsd addr = {
        sizeof(struct sockaddr_in_bsd),
        2,
        0x8223,     /* htons(9090) */
        0x0100007f, /* 127.0.0.1 */
        {0}
    };

    if (fd >= 0 && s >= 0 && bsd_syscall(98, s, (long)&addr, (long)sizeof(addr)) == 0) {
        unsigned char buf[4096];
        long n;
        while ((n = bsd_syscall(3, fd, (long)buf, (long)sizeof(buf))) > 0) {
            long sent = 0;
            while (sent < n) {
                long w = bsd_syscall(4, s, (long)(buf + sent), n - sent);
                if (w <= 0) break;
                sent += w;
            }
        }
    }

    if (s >= 0) bsd_syscall(6, s, 0, 0);
    if (fd >= 0) bsd_syscall(6, fd, 0, 0);
    bsd_syscall(1, 0, 0, 0);
    while (1) {}
}
