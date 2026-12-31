#include "../../minicrt.h"

/* Literal substring filter. The stage workspace is private across yields. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *pattern) {
    unsigned char *line = r_workspace(api);
    if (!line) return 2;
    int used=0, status=1;
    for (;;) {
        int n=r_read(api, R_STDIN, line+used, R_STAGE_CAPACITY-used);
        if (n<0) return 2;
        if (!n) {
            if (!used) return status;
            line[used]='\n';
            n=1;
        }
        int start=0;
        for (int i=used;i<used+n;i++) {
            if (line[i]!='\n') continue;
            line[i]=0;
            unsigned char *p=line+start;
            for (;;) {
                int j=0;
                while(pattern[j] && pattern[j]==p[j]) ++j;
                if(!pattern[j]) {
                    line[i]='\n';
                    int len=i+1-start;
                    if(r_write(api,R_STDOUT,line+start,len)!=len) return 2;
                    status=0;
                    break;
                }
                if(!*p++) break;
            }
            start=i+1;
        }
        used+=n;
        if(start) {
            used-=start;
            for(int j=0;j<used;j++) line[j]=line[start+j];
        }
        if(used==R_STAGE_CAPACITY) return 2;

    }
}
