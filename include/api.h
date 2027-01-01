#ifndef RISC_API_H
#define RISC_API_H
/* Guest-to-guest calls using the RV32I ILP32 C ABI. No host callbacks. */
#define RISC_API_VERSION 1u
#define RISC_FS_VERSION 2u
/* RISC Font v1.41+ resolves guest paths for read_file, write_file,
   RS_OPEN, RS_VIEW and RS_UNLINK. Limits exclude the terminating NUL.
   Keep fs_version at 2 for existing binaries that test exact equality. */
#define R_PATH_MAX 128u
#define R_NAME_MAX 7u
#define R_DESCRIPTOR_CAPACITY 8192u /* v1.42+, via RS_OPEN */
typedef unsigned int u32;
typedef unsigned char u8;
struct RiscAPI {
    u32 version;
    void (*putc)(char);
    void (*puts)(const char *);
    void (*putu)(u32); /* 0..65535 */
    int (*read_file)(const char *, char *, u32); /* length or -1 */
    int (*write_file)(const char *, const char *); /* 0 or -1 */
    /* Stable v1 prefix above. The extension is valid on v0.5 and later. */
    u32 fs_version;
    int (*syscall)(u32 number, u32 a, u32 b, u32 c);
};
/* RS_WORKSPACE is available to scheduled stages in v1.44. */
#define R_STAGE_CAPACITY 2048u
enum {RS_OPEN=1,RS_READ,RS_WRITE,RS_CLOSE,RS_SEEK,RS_UNLINK,RS_SIZE,RS_VIEW,RS_ARGS,RS_WORKSPACE};
/* RS_READ returns a byte count, zero at EOF or for a zero request, or -1
   on error. A waiting foreground or pipe read has no result until resumed.
   v1.48 disk programs can read interactive stdin. File and pipe bindings win. */
enum {R_STDIN=0,R_STDOUT=1,R_STDERR=2};
enum {R_O_RDONLY=0,R_O_WRONLY=1,R_O_RDWR=2,R_O_CREAT=0x100,R_O_TRUNC=0x200};
enum {R_SEEK_SET=0,R_SEEK_CUR=1,R_SEEK_END=2};
#define R_FILE_CAPACITY 128u
#define APP_ENTRY __attribute__((section(".text.entry"),used))
typedef int (*RiscEntry)(const struct RiscAPI *, const char *);
#endif
