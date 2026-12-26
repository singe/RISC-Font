#ifndef PARSE_H
#define PARSE_H
static inline const char *skip(const char *p){while(*p==' ')p++;return p;}
static inline int parse(const char **in, unsigned *out){
    const char *p=skip(*in);unsigned n=0;
    if(*p<'0'||*p>'9')return 0;
    do {volatile unsigned t=n;n=(t<<3)+(t<<1)+(*p++-'0');if(n>99)return 0;}while(*p>='0'&&*p<='9');
    *in=skip(p);*out=n;return 1;
}
#endif
