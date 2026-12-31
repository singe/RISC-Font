#ifndef FILTER_H
#define FILTER_H
#include "stage.h"
/* Drain every upstream stage, including on invalid options or oversized data.
 * One full file, an extra sentinel byte, and 256 bytes of output staging fit. */
#define TASK(name) unsigned name(stream read, stream write, byte **args, byte *buf)
static inline unsigned gather(stream read, byte *buf) {
    unsigned used=0,n;
    while ((n=read(buf+(used<=1524?used:0),64))!=0) used+=n;
    return used;
}
#define INPUT unsigned size=gather(read,buf); if(size>1524)return 2
#define FILTER INPUT; if(args[0])return 2
static inline unsigned length(byte *p){unsigned n=0;while(p[n])++n;return n;}
static inline void line(stream write,byte *p,unsigned n,byte *buf){
    if(n)write(p,n);
    buf[0]='\n';write(buf,1);
}
#endif
