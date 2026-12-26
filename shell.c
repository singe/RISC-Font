/* Freestanding, genuine RV32I guest command monitor. No host dependencies. */
typedef unsigned char u8;
typedef unsigned int u32;
#define INPUT ((volatile const u8*)0x4000)
#define UART (*(volatile u8*)0x4100)
#define SLOTS 2
#define NAMELEN 8
#define DATALEN 24
struct entry {char name[NAMELEN];char value[DATALEN];};
static struct entry vars[SLOTS],files[SLOTS];
static void putc(char c){UART=(u8)c;}
static __attribute__((noinline)) void puts0(const char *s){while(*s)putc(*s++);}
static void line(const char *s){puts0(s);putc('\n');}
static __attribute__((noinline)) int eq(const char*a,const char*b){
 while(*a&&*a==*b){a++;b++;}return *a==*b;
}
static __attribute__((noinline)) void copy(char*d,const char*s,u32 n){
 if(n){while(--n&&*s)*d++=*s++;*d=0;}
}
static __attribute__((noinline)) char* token(char**p){
 char*s=*p;while(*s==' ')s++;char*start=s;
 while(*s&&*s!=' ')s++;
 if(*s)*s++=0;while(*s==' ')s++;
 *p=s;return start;
}
static __attribute__((noinline)) struct entry* find(struct entry *t,const char *name,int create){
 struct entry *free=0;
 if(!*name)return 0;
 for(u32 i=0;i<SLOTS;i++){
  if(t[i].name[0]){if(eq(t[i].name,name))return t+i;}
  else if(!free)free=t+i;
 }
 if(create&&free){copy(free->name,name,NAMELEN);return free;}return 0;
}
static __attribute__((noinline)) void listing(struct entry*t){
 int any=0;
 for(u32 i=0;i<SLOTS;i++)if(t[i].name[0]){
  if(any)putc(' ');puts0(t[i].name);any=1;
 }
 putc('\n');
}
static __attribute__((noinline)) void number(u32 n){
 /* sum command is bounded 0..9 -> 0..45; no M extension necessary. */
 volatile u32 v=n;u32 tens=0;while(v>=10){v-=10;tens++;}n=v;
 if(tens)putc('0'+tens);putc('0'+n);putc('\n');
}
static __attribute__((noinline)) void command(char *p){
 char *cmd=token(&p);
 if(!*cmd)return;
 if(eq(cmd,"echo")){line(p);return;}
 if(eq(cmd,"help")){line("ECHO SUM SET GET WRITE CAT LS RM");return;}
 if(eq(cmd,"sum")){
  if(p[0]<'0'||p[0]>'9'||p[1]){line("ERR");return;}
  volatile u32 n=p[0]-'0';u32 s=0;while(n){s+=n;n--;}
  number(s);return;
 }
 if(eq(cmd,"ls")){listing(files);return;}
 int create=eq(cmd,"set")||eq(cmd,"write");
 int variable=eq(cmd,"set")||eq(cmd,"get");
 int del=eq(cmd,"rm");
 if(create||variable||del||eq(cmd,"cat")){
  char*name=token(&p);
  // Reject overlong key/value instead of silently truncating it.
  u32 n=0;while(name[n])n++;
  if(!n||n>=NAMELEN){line("ERR");return;}
  if(create){n=0;while(p[n])n++;if(n>=DATALEN){line("ERR");return;}}
  struct entry*e=find(variable?vars:files,name,create);
  if(!e){line("ERR");return;}
  if(create){copy(e->value,p,DATALEN);return;}
  if(del){e->name[0]=0;e->value[0]=0;return;}
  line(e->value);return;
 }
 line("ERR");
}
void shell(void){
 char buf[65];u32 n=0;
 /* Copy the transcript from the virtual input device into writable guest RAM.
    A semicolon or LF delimits commands. All state is private to this boot. */
 while(n<64){u8 c=INPUT[n];if(!c)break;buf[n++]=(char)c;}
 buf[n]=0;
 char*p=buf;
 while(*p){
  char*next=p;while(*next&&*next!=';'&&*next!='\n')next++;
  if(*next){*next++=0;command(p);p=next;}
  else{command(p);break;}
 }
}
