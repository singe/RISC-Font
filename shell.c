/* Freestanding, genuine RV32I guest command monitor. No host dependencies. */
#include "api.h"
#define INPUT ((volatile const u8*)0x4000)
#define UART (*(volatile u8*)0x4400)
#define SLOTS 2
#define NAMELEN 8
#define DATALEN 24
struct entry {char name[NAMELEN];char value[DATALEN];};
static struct entry vars[SLOTS],files[SLOTS];
static u32 last_status, loaded_entry;
#define PAYLOAD ((volatile const u32*)0x4200)
#define EXEC_BASE 0x2800u
#define EXEC_GATE (*(volatile u32*)0x4404)
#define IMAGE_MAGIC 0x34584652u /* RFX4 */
#define IMAGE_MAX 192u
#define CATALOG_MAGIC 0x33505352u
struct app_record {char name[8];u32 entry;u32 text_size;};
struct catalog {u32 magic,count;struct app_record apps[4];};
#define CATALOG ((const volatile struct catalog*)0x1780)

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
static __attribute__((noinline)) void putu(u32 n){
 if(n>65535){putc('?');return;}
 static const u32 powers[]={10000,1000,100,10,1};u32 seen=0;
 volatile u32 v=n;
 for(u32 i=0;i<5;i++){
  u32 p=powers[i],d=0;while(v>=p){v-=p;d++;}
  if(d||seen||i==4){putc('0'+d);seen=1;}
 }
}
static int validstr(const char *s,u32 cap){
 while(cap--){if(!*s++)return 1;}return 0;
}
static int read_file(const char *name,char *dst,u32 cap){
 struct entry *e=find(files,name,0);if(!e)return -1;
 u32 n=0;while(e->value[n])n++;if(n>=cap)return -1;
 copy(dst,e->value,cap);return (int)n;
}
static int write_file(const char *name,const char *data){
 if(!*name||!validstr(name,NAMELEN)||!validstr(data,DATALEN))return -1;
 for(const char *p=name;*p;p++)if(*p==' ')return -1;
 struct entry *e=find(files,name,1);if(!e)return -1;
 copy(e->value,data,DATALEN);return 0;
}
static const struct RiscAPI api={RISC_API_VERSION,putc,puts0,putu,read_file,write_file};
/* Input device: byte length, then RFX4 header (magic, size, text size,
   entry offset), then a padded flat RV32I image linked at EXEC_BASE.
   The guest copies bytes into RAM and seals only the text range for fetch. */
static __attribute__((noinline)) void load_image(void){
 loaded_entry=0;EXEC_GATE=0;
 u32 len=PAYLOAD[0],size=PAYLOAD[2],text=PAYLOAD[3],entry=PAYLOAD[4];
 if(PAYLOAD[1]!=IMAGE_MAGIC||size<4||size>IMAGE_MAX||(size&3)||
    len!=size+16||text<4||text>size||(text&3)||entry>=text||(entry&3)){
  last_status=2;line("BAD IMAGE");return;
 }
 volatile u32 *dst=(volatile u32*)EXEC_BASE;
 for(u32 i=0;i<size/4;i++)dst[i]=PAYLOAD[5+i];
 EXEC_GATE=text;loaded_entry=EXEC_BASE+entry;last_status=0;line("LOADED");
}
static void exec_image(const char *args){
 if(!loaded_entry){last_status=127;line("NO IMAGE");return;}
 last_status=(u32)((RiscEntry)loaded_entry)(&api,args)&255;
}
static u32 app_count(void){
 u32 n=CATALOG->count;
 return CATALOG->magic==CATALOG_MAGIC&&n<=4?n:0;
}
static void programs(void){
 u32 n=app_count();
 for(u32 i=0;i<n;i++){
  if(i)putc(' ');
  for(u32 j=0;j<8;j++){char c=CATALOG->apps[i].name[j];if(!c)break;putc(c);}
 }
 putc('\n');
}
static void launch(char *p){
 char *name=token(&p);u32 n=app_count();
 for(u32 i=0;i<n;i++){
  const volatile struct app_record *a=&CATALOG->apps[i];
  u32 j=0;while(j<8&&name[j]&&name[j]==a->name[j])j++;
  if(j<8&&!name[j]&&!a->name[j]&&j){
   u32 entry=a->entry;
   if(entry&&entry<0x1780&&!(entry&3)){last_status=(u32)((RiscEntry)entry)(&api,p)&255;return;}
  }
 }
 last_status=127;line("NO APP");
}
static __attribute__((noinline)) void command(char *p){
 char *cmd=token(&p);
 if(!*cmd)return;
 if(eq(cmd,"echo")){line(p);return;}
 if(eq(cmd,"help")){line("ECHO SUM SET GET WRITE CAT LS RM");line("PROGRAMS RUN STATUS LOAD EXEC");return;}
 if(eq(cmd,"load")){load_image();return;}
 if(eq(cmd,"exec")){exec_image(p);return;}
 if(eq(cmd,"run")){launch(p);return;}
 if(eq(cmd,"programs")){programs();return;}
 if(eq(cmd,"status")){putu(last_status);putc('\n');return;}
 if(eq(cmd,"sum")){
  if(p[0]<'0'||p[0]>'9'||p[1]){line("ERR");return;}
  volatile u32 n=p[0]-'0';u32 s=0;while(n){s+=n;n--;}
  putu(s);putc('\n');return;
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
