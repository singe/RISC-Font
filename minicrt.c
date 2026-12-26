#include "minicrt.h"
void *memcpy(void *dst,const void *src,size_t n){u8 *d=dst;const u8 *s=src;while(n--)*d++=*s++;return dst;}
void *memset(void *dst,int val,size_t n){u8 *d=dst;while(n--)*d++=(u8)val;return dst;}
size_t strlen(const char *s){size_t n=0;while(s[n])n++;return n;}
int strcmp(const char *a,const char *b){while(*a&&*a==*b){a++;b++;}return (u8)*a-(u8)*b;}
int memcmp(const void *a,const void *b,size_t n){const u8 *x=a,*y=b;while(n--){int d=*x++-*y++;if(d)return d;}return 0;}
int r_uint(const char *s,u32 *out){
 u32 n=0;if(!*s)return -1;
 while(*s){if(*s<'0'||*s>'9')return -1;volatile u32 v=n;n=(v<<3)+(v<<1)+(u32)(*s++-'0');if(n>65535)return -1;}
 *out=n;return 0;
}
