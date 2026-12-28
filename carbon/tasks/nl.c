#include "filter.h"
/* Number every line, including empty lines. Four digits cover a full file. */
TASK(nl){
    INPUT;
    if(!args[0]||!args[1]||!args[2]||args[3])return 2;
    byte *a=args[0],*b=args[1],*c=args[2];
    if(a[0]!='-'||a[1]!='b'||a[2]!='a'||a[3]||b[0]!='-'||b[1]!='w'||b[2]!='1'||b[3]||c[0]!='-'||c[1]!='s'||!c[2]||c[3])return 2;
    byte *digits=buf+1536;
    unsigned first=3;
    digits[3]='0';digits[4]=c[2];
    for(unsigned i=0;i<size;){
        unsigned k=3;
        while(digits[k]=='9'){
            digits[k--]='0';
            if(k<first)digits[first=k]='0';
        }
        ++digits[k];
        write(digits+first,5-first);
        unsigned start=i;
        while(i<size&&buf[i++]!='\n'){}
        write(buf+start,i-start);
    }
    return 0;
}
