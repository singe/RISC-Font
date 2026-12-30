#ifndef RISC_MINICRT_H
#define RISC_MINICRT_H
#include "api.h"
/* Context-based, freestanding C runtime. File descriptors are guest-only. */
typedef unsigned int size_t;
static inline unsigned char *r_workspace(const struct RiscAPI *a){int p=a->syscall(RS_WORKSPACE,0,0,0);return p>0?(unsigned char *)p:0;}
static inline int r_open(const struct RiscAPI *a,const char *name,u32 flags){return a->syscall(RS_OPEN,(u32)name,flags,0);}
static inline int r_read(const struct RiscAPI *a,int fd,void *b,u32 n){return a->syscall(RS_READ,(u32)fd,(u32)b,n);}
static inline int r_write(const struct RiscAPI *a,int fd,const void *b,u32 n){return a->syscall(RS_WRITE,(u32)fd,(u32)b,n);}
static inline int r_close(const struct RiscAPI *a,int fd){return a->syscall(RS_CLOSE,(u32)fd,0,0);}
static inline int r_seek(const struct RiscAPI *a,int fd,int off,u32 whence){return a->syscall(RS_SEEK,(u32)fd,(u32)off,whence);}
static inline int r_unlink(const struct RiscAPI *a,const char *name){return a->syscall(RS_UNLINK,(u32)name,0,0);}
static inline int r_size(const struct RiscAPI *a,int fd){return a->syscall(RS_SIZE,(u32)fd,0,0);}
void *memcpy(void *dst,const void *src,size_t n);
void *memset(void *dst,int val,size_t n);
size_t strlen(const char *s);
int strcmp(const char *a,const char *b);
int memcmp(const void *a,const void *b,size_t n);
int r_uint(const char *s,u32 *out); /* decimal 0..65535 or -1 */
/* Startup calls this instead of an OS-dependent main. argv[0] is "risc". */
int risc_main(const struct RiscAPI *api,int argc,char **argv);
#endif
