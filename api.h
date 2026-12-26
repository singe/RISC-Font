#ifndef RISC_API_H
#define RISC_API_H
/* Guest-to-guest calls using the RV32I ILP32 C ABI. No host callbacks. */
#define RISC_API_VERSION 1u
typedef unsigned int u32;
typedef unsigned char u8;
struct RiscAPI {
    u32 version;
    void (*putc)(char);
    void (*puts)(const char *);
    void (*putu)(u32); /* 0..65535 */
    int (*read_file)(const char *, char *, u32); /* length or -1 */
    int (*write_file)(const char *, const char *); /* 0 or -1 */
};
#define APP_ENTRY __attribute__((section(".text.entry"),used))
typedef int (*RiscEntry)(const struct RiscAPI *, const char *);
#endif
