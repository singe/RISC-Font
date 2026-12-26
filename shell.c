/* Freestanding, genuine RV32I guest command monitor. No host dependencies. */
#include "api.h"
#define INPUT ((volatile const u8*)0x4000)
#define UART (*(volatile u8*)0x4800)
#define SLOTS 2
#define NAMELEN 8
#define DATALEN 24
struct entry {char name[NAMELEN];char value[DATALEN];};
static struct entry vars[SLOTS];
#define FSLOTS 8
#define FDS 4
struct file {char name[NAMELEN];u32 len;u8 data[R_FILE_CAPACITY];};
struct fd {struct file *file;u32 pos,mode,pad;};
static struct file files[FSLOTS];
static struct fd descriptors[FDS];
static u32 last_status, loaded_entry;
#define PAYLOAD ((volatile const u32*)0x4200)
#define EXEC_BASE 0x2800u
#define EXEC_GATE (*(volatile u32*)0x4804)
#define IMAGE_MAGIC 0x34584652u /* RFX4 */
#define IMAGE_MAX 1024u
#define IMAGE_DMA (*(volatile u32*)0x4808)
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
static void listing(void){
 int any=0;
 for(struct file *f=files;f<files+FSLOTS;f++)if(f->name[0]){
  if(any)putc(' ');puts0(f->name);any=1;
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
static int validname(const char *s){
 if(!*s)return 0;
 for(u32 i=0;i<NAMELEN;i++){
  if(!s[i])return 1;
  if(s[i]==' ')return 0;
 }
 return 0;
}
static __attribute__((noinline)) struct file *file_find(const char *name,int create){
 if(!validname(name))return 0;
 struct file *empty=0;
 for(struct file *f=files;f<files+FSLOTS;f++){
  if(f->name[0]){if(f->name[0]==name[0]&&eq(f->name,name))return f;}
  else if(!empty)empty=f;
 }
 if(create&&empty){copy(empty->name,name,NAMELEN);empty->len=0;return empty;}
 return 0;
}
typedef u32 aliasword __attribute__((may_alias));
static __attribute__((noinline)) void bytes_copy(u8 *d,const u8 *s,u32 n){
 if(!(((u32)d|(u32)s)&3)){
  while(n>=4){*(aliasword*)d=*(const aliasword*)s;d+=4;s+=4;n-=4;}
 }
 while(n--)*d++=*s++;
}
static int read_file(const char *name,char *dst,u32 cap){
 struct file *f=file_find(name,0);if(!f||f->len>=cap)return -1;
 bytes_copy((u8*)dst,f->data,f->len);dst[f->len]=0;return (int)f->len;
}
static __attribute__((noinline)) int write_text(const char *name,const char *data,int newline){
 u32 n=0;while(n<=R_FILE_CAPACITY&&data[n])n++;
 if(n+(u32)newline>R_FILE_CAPACITY)return -1;
 struct file *f=file_find(name,1);if(!f)return -1;
 u32 pos=newline?f->len:0;
 if(pos+n+(u32)newline>R_FILE_CAPACITY)return -1;
 if(n)bytes_copy(f->data+pos,(const u8*)data,n);f->len=pos+n;
 if(newline)f->data[f->len++]='\n';
 return 0;
}
static int write_file(const char *name,const char *data){return write_text(name,data,0);}
static void close_all(void){
 for(struct fd *d=descriptors;d<descriptors+FDS;d++)d->file=0;
}
static int unlink_file(const char *name){
 struct file *f=file_find(name,0);if(!f)return -1;
 for(struct fd *d=descriptors;d<descriptors+FDS;d++)if(d->file==f)return -1;
 f->name[0]=0;f->len=0;return 0;
}
/* Numbered guest-only POSIX-like calls. There is no host syscall forwarding. */
static __attribute__((noinline)) int fs_call(u32 op,u32 a,u32 b,u32 c){
 if(op==RS_OPEN){
  u32 mode=b&3;
  if((b&~0x303u)||mode==3||((b&R_O_TRUNC)&&mode==R_O_RDONLY))return -1;
  struct fd *d=descriptors;
  while(d<descriptors+FDS&&d->file)d++;
  if(d==descriptors+FDS)return -1;
  struct file *f=file_find((const char*)a,(b&R_O_CREAT)!=0);if(!f)return -1;
  if(b&R_O_TRUNC)f->len=0;
  d->file=f;d->mode=mode;d->pos=0;return (int)(d-descriptors)+3;
 }
 if(op==RS_UNLINK)return unlink_file((const char*)a);
 if(op==RS_WRITE&&(a==1||a==2)){
  if(c>R_FILE_CAPACITY)return -1;
  for(u32 i=0;i<c;i++)putc(((const char*)b)[i]);return (int)c;
 }
 if(a<3||a>=3+FDS)return -1;
 struct fd *d=&descriptors[a-3];struct file *f=d->file;
 if(!f)return -1;
 if(op==RS_CLOSE){d->file=0;return 0;}
 if(op==RS_SIZE)return (int)f->len;
 if(op==RS_SEEK){
  int off=(int)b;if(off<-(int)R_FILE_CAPACITY||off>(int)R_FILE_CAPACITY||c>2)return -1;
  int pos=off+(c==R_SEEK_END?(int)f->len:c==R_SEEK_CUR?(int)d->pos:0);
  if(pos<0||(u32)pos>f->len)return -1;d->pos=(u32)pos;return pos;
 }
 if(d->pos>f->len)return -1;
 if(op==RS_READ){
  if(d->mode==R_O_WRONLY)return -1;
  u32 n=f->len-d->pos;if(c<n)n=c;
  bytes_copy((u8*)b,f->data+d->pos,n);d->pos+=n;return (int)n;
 }
 if(op==RS_WRITE){
  if(d->mode==R_O_RDONLY||c>R_FILE_CAPACITY-d->pos)return -1;
  bytes_copy(f->data+d->pos,(const u8*)b,c);d->pos+=c;
  if(d->pos>f->len)f->len=d->pos;return (int)c;
 }
 return -1;
}
static const struct RiscAPI api={RISC_API_VERSION,putc,puts0,putu,read_file,write_file,RISC_FS_VERSION,fs_call};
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
 IMAGE_DMA=size;
 EXEC_GATE=text;loaded_entry=EXEC_BASE+entry;last_status=0;line("LOADED");
}
static void exec_image(const char *args){
 if(!loaded_entry){last_status=127;line("NO IMAGE");return;}
 close_all();last_status=(u32)((RiscEntry)loaded_entry)(&api,args)&255;close_all();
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
   if(entry&&entry<0x1780&&!(entry&3)){close_all();last_status=(u32)((RiscEntry)entry)(&api,p)&255;close_all();return;}
  }
 }
 last_status=127;line("NO APP");
}
static __attribute__((noinline)) void command(char *p){
 char *cmd=token(&p);if(!*cmd)return;
 switch(*cmd){
 case 'e':
  if(eq(cmd,"echo")){line(p);return;}
  if(eq(cmd,"exec")){exec_image(p);return;}
  break;
 case 'h':
  if(eq(cmd,"help")){line("ECHO SUM SET GET WRITE CAT LS RM");line("PROGRAMS RUN STATUS LOAD EXEC");line("WRITELN");return;}
  break;
 case 'l':
  if(eq(cmd,"load")){load_image();return;}
  if(eq(cmd,"ls")){listing();return;}
  break;
 case 'r':
  if(eq(cmd,"run")){launch(p);return;}
  if(eq(cmd,"rm")){if(unlink_file(token(&p)))line("ERR");return;}
  break;
 case 'p':
  if(eq(cmd,"programs")){programs();return;}
  break;
 case 's':
  if(eq(cmd,"status")){putu(last_status);putc('\n');return;}
  if(eq(cmd,"sum")){
   if(p[0]<'0'||p[0]>'9'||p[1]){line("ERR");return;}
   volatile u32 n=p[0]-'0';u32 s=0;while(n){s+=n;n--;}
   putu(s);putc('\n');return;
  }
  if(eq(cmd,"set")){
   char *name=token(&p);
   if(!validname(name)||!validstr(p,DATALEN)){line("ERR");return;}
   struct entry *v=find(vars,name,1);if(!v){line("ERR");return;}
   copy(v->value,p,DATALEN);return;
  }
  break;
 case 'g':
  if(eq(cmd,"get")){
   char *name=token(&p);struct entry *v=find(vars,name,0);
   if(!v)line("ERR");else line(v->value);return;
  }
  break;
 case 'w': {
  int nl=eq(cmd,"writeln");
  if(nl||eq(cmd,"write")){
   char *name=token(&p);if(write_text(name,p,nl))line("ERR");return;
  }
  break;
 }
 case 'c':
  if(eq(cmd,"cat")){
   struct file *f=file_find(token(&p),0);
   if(!f){line("ERR");return;}
   for(u32 i=0;i<f->len;i++)putc((char)f->data[i]);
   if(!f->len||f->data[f->len-1]!='\n')putc('\n');return;
  }
  break;
 }
 line("ERR");
}
void shell(void){
 char buf[129];u32 n=0;
 /* Copy the transcript from the virtual input device into writable guest RAM.
    A semicolon or LF delimits commands. All state is private to this boot. */
 while(n<128){u8 c=INPUT[n];if(!c)break;buf[n++]=(char)c;}
 buf[n]=0;
 char*p=buf;
 while(*p){
  char*next=p;while(*next&&*next!=';'&&*next!='\n')next++;
  if(*next){*next++=0;command(p);p=next;}
  else{command(p);break;}
 }
}
