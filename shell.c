/* Freestanding, genuine RV32I guest command monitor. No host dependencies. */
#include "api.h"
#define INPUT ((volatile const u8*)0x5400)
#define UART (*(volatile u8*)0x5c00)
#define SLOTS 2
#define NAMELEN 8
#define DATALEN 24
struct entry {char name[NAMELEN];char value[DATALEN];};

#define FSLOTS 8
#define FDS 4
struct file {char name[NAMELEN];u32 len;u8 data[R_FILE_CAPACITY];};
struct fd {struct file *file;u32 pos,mode,pad;};
/* Persistent data is deliberately contiguous with the loaded image.
   It is restored only at a command boundary, never as a live CPU stack. */
#define SESSION_MAGIC 0x38435352u /* RSC8 */
#define SESSION_VERSION 3u
#define LEGACY_MAGIC 0x36435352u /* RSC6 */
#define SESSION_FLAG (*(volatile const u8*)0x5500)
#define SESSION_COMMIT (*(volatile u32*)0x5c0c)
struct session_state {
 u32 magic,version,status,entry,text;
 struct entry vars[SLOTS];
 struct file files[FSLOTS];
};
static struct session_state state __attribute__((section(".session")));
_Static_assert(sizeof(struct session_state)<=0x500,"session header overlaps executable");
#define vars (state.vars)
#define files (state.files)
#define last_status (state.status)
#define loaded_entry (state.entry)
static struct fd descriptors[FDS];
/* Volatile stdio streams, never included in the opaque checkpoint. */
static struct file *redirect_file,*stdin_file;
static u32 stdin_pos;
static struct file pipes[2];
#define MAX_STAGES 3
static u32 redirect_error;
#define PAYLOAD ((volatile const u32*)0x5600)
#define EXEC_BASE 0x2800u
#define EXEC_GATE (*(volatile u32*)0x5c04)
#define IMAGE_MAGIC 0x34584652u /* RFX4 */
#define IMAGE_MAX 1024u
#define IMAGE_ACTIVATE (*(volatile u32*)0x5c10)
#define NAMED_SLOTS 3
struct installed {char name[NAMELEN];u32 size,text,entry,pad[3];};
struct image_catalogue {u32 legacy_size;struct installed named[NAMED_SLOTS];};
static struct image_catalogue images __attribute__((section(".catalogue")));
_Static_assert(sizeof(struct image_catalogue)<=0x80,"catalogue metadata overflow");
#define IMAGE_DMA (*(volatile u32*)0x5c08)
#define CATALOG_MAGIC 0x33505352u
struct app_record {char name[8];u32 entry;u32 text_size;};
struct catalog {u32 magic,count;struct app_record apps[4];};
#define CATALOG ((const volatile struct catalog*)0x2780)
/* Script extension uses a separately mapped read-only ROM bank at 0x6000. */
#define SCRIPT __attribute__((section(".script"),noinline))
static u32 script_mode,source_depth,protected_args,job_mode;
#define JOB_CAP 384u
struct saved_stage {u32 off;char in[8],out[8];u32 append,pad[2];};
struct saved_job {
 u32 len,pos,active,link,count,next,protected;
 struct saved_stage stage[3];
 struct file pipe;
 char cmd[129];u8 pad[3];
 u8 text[JOB_CAP+1];
};
static struct saved_job job __attribute__((section(".job")));
_Static_assert(sizeof(struct saved_job)<=0x340,"job checkpoint overflow");
static SCRIPT int job_valid(void);
static SCRIPT void batch_start(char *p);
static SCRIPT void resume_job(void);
static SCRIPT void job_prepare(char *p,int meta);
static SCRIPT int pending_control(void);

static const char *script_args;
static SCRIPT void script_run(const volatile u8 *src);
static void transcript(const volatile u8 *src);
static SCRIPT void source_file(char *p);
/* The high bit protects literal spaces/metacharacters during guest parsing.
   0x80 preserves an empty word. It never reaches application raw args. */
static SCRIPT void unquote(char *p){
 char *d=p;
 while(*p){u8 c=(u8)*p++;if(c!=128)*d++=c&127;}
 *d=0;
}

static void putc(char c){
 if(!redirect_file){UART=(u8)c;return;}
 if(redirect_file->len<R_FILE_CAPACITY)redirect_file->data[redirect_file->len++]=(u8)c;
 else redirect_error=1;
}
static __attribute__((noinline)) void puts0(const char *s){
 struct file *f=redirect_file;
 if(!f){while(*s)UART=(u8)*s++;return;}
 u32 pos=f->len;while(*s&&pos<R_FILE_CAPACITY)f->data[pos++]=(u8)*s++;
 f->len=pos;if(*s)redirect_error=1;
}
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
 *p=s;if(script_mode)unquote(start);return start;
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
static SCRIPT void listing(void){
 int any=0;
 for(struct file *f=files;f<files+FSLOTS;f++)if(f->name[0]){
  if(any)putc(' ');puts0(f->name);any=1;
 }
 putc('\n');
}
static __attribute__((noinline)) void putu(u32 n){
 if(n>65535){putc('?');return;}
 if(n<10){putc('0'+n);return;}
 static const u32 powers[]={10000,1000,100,10,1};
 u32 start=n>=10000?0:n>=1000?1:n>=100?2:3;
 volatile u32 v=n;
 for(u32 i=start;i<5;i++){
  u32 p=powers[i],d=0;while(v>=p){v-=p;d++;}
  putc('0'+d);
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
/* Binary-safe stdout: a numbered write either fits in full or fails. */
static __attribute__((noinline)) int stream_write(const u8 *data,u32 n){
 struct file *f=redirect_file;
 if(n>R_FILE_CAPACITY)return -1;
 if(!f){for(u32 i=0;i<n;i++)UART=data[i];return (int)n;}
 if(n>R_FILE_CAPACITY-f->len){redirect_error=1;return -1;}
 bytes_copy(f->data+f->len,data,n);f->len+=n;return (int)n;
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
 struct file *f=file_find(name,0);if(!f||f==redirect_file||f==stdin_file)return -1;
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
 if(op==RS_ARGS)return (int)script_args;
 /* Optional v0.8 read-only guest buffer view, no host callback. Old
    clients keep the same ABI; unsupported older kernels return -1. */
 if(op==RS_VIEW){
  struct file *f=a?file_find((const char*)a,0):stdin_file;
  if(!f){if(a)return -1;*(u32*)b=0;return 0;}
  u32 pos=a?0:stdin_pos;if(pos>f->len)pos=f->len;
  *(u32*)b=f->len-pos;if(!a)stdin_pos=f->len;
  return (int)(f->data+pos);
 }

 if(op==RS_READ&&a==0){
  if(!stdin_file||stdin_pos>=stdin_file->len)return 0;
  u32 n=stdin_file->len-stdin_pos;if(c<n)n=c;
  bytes_copy((u8*)b,stdin_file->data+stdin_pos,n);stdin_pos+=n;return (int)n;
 }
 if(op==RS_WRITE&&a==1)return stream_write((const u8*)b,c);
 if(op==RS_WRITE&&a==2){
  if(c>R_FILE_CAPACITY)return -1;
  for(u32 i=0;i<c;i++)UART=((const u8*)b)[i];return (int)c;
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
/* The catalogue is guest-managed. The four banks contain flat RFX4
   images; a ROM-origin transfer selects a bounded bank and copies to
   the fixed, nonpersistent executable overlay. Only the overlay can be
   sealed/executed. The host does not inspect image or catalogue bytes. */
static int appname(const char *p){
 if(*p<'a'||*p>'z')return 0;
 for(u32 i=1;i<NAMELEN;i++){
  char c=p[i];if(!c)return 1;
  if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'))return 0;
 }
 return 0;
}
static int find_named(const char *name,int create){
 int empty=-1;
 for(int i=0;i<NAMED_SLOTS;i++){
  if(images.named[i].name[0]){if(eq(name,images.named[i].name))return i;}
  else if(empty<0)empty=i;
 }
 return create?empty:-1;
}
static int valid_image(u32 size,u32 text,u32 entry){
 return size>=4&&size<=IMAGE_MAX&&!(size&3)&&text>=4&&text<=size&&!(text&3)&&entry<text&&!(entry&3);
}
static __attribute__((noinline)) void load_image(char *p){
 char *name=token(&p);int named=*name!=0,i=-1;
 if(named){
  if(*p||!appname(name)){last_status=2;line("BAD NAME");return;}
  i=find_named(name,1);
  if(i<0){last_status=1;line("CAT FULL");return;}
 }else{
  /* Preserve the v0.7 unnamed load semantics. */
  loaded_entry=0;state.text=0;images.legacy_size=0;
 }
 u32 len=PAYLOAD[0],size=PAYLOAD[2],text=PAYLOAD[3],entry=PAYLOAD[4];
 if(PAYLOAD[1]!=IMAGE_MAGIC||len!=size+16||!valid_image(size,text,entry)){
  last_status=2;line("BAD IMAGE");return;
 }
 EXEC_GATE=0;
 IMAGE_DMA=((u32)(i+1)<<16)|size;
 if(named){
  struct installed *a=&images.named[i];
  copy(a->name,name,NAMELEN);a->size=size;a->text=text;a->entry=entry;
 }else{
  images.legacy_size=size;state.text=text;loaded_entry=EXEC_BASE+entry;
 }
 last_status=0;line("LOADED");
}
static void unload_image(char *p){
 char *name=token(&p);
 if(*p){last_status=2;line("BAD NAME");return;}
 if(!*name){loaded_entry=state.text=images.legacy_size=0;}
 else{
  int i=find_named(name,0);
  if(i<0){last_status=127;line("NO APP");return;}
  struct installed *a=&images.named[i];a->name[0]=0;a->size=a->text=a->entry=0;
 }
 last_status=0;line("UNLOADED");
}
static SCRIPT u32 call_script_app(RiscEntry entry,const char *args){
 char raw[129];copy(raw,args,sizeof(raw));unquote(raw);
 script_args=args;u32 rc=(u32)entry(&api,raw)&255;script_args=0;return rc;
}
static __attribute__((noinline)) u32 call_app(RiscEntry entry,const char *args){
 close_all();
 u32 rc=script_mode?call_script_app(entry,args):(u32)entry(&api,args)&255;
 close_all();return rc;
}
static __attribute__((noinline)) void invoke(u32 bank,u32 size,u32 text,u32 entry,const char *args){
 EXEC_GATE=0;IMAGE_ACTIVATE=(bank<<16)|size;EXEC_GATE=text;
 last_status=call_app((RiscEntry)(EXEC_BASE+entry),args);
 EXEC_GATE=0;
}
static int launch_named(const char *name,const char *args){
 int i=find_named(name,0);
 if(i<0)return 0;
 struct installed *a=&images.named[i];
 invoke((u32)i+1,a->size,a->text,a->entry,args);return 1;
}
static void exec_image(const char *args){
 if(!loaded_entry){last_status=127;line("NO IMAGE");return;}
 invoke(0,images.legacy_size,state.text,loaded_entry-EXEC_BASE,args);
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
 for(int i=0;i<NAMED_SLOTS;i++)if(images.named[i].name[0]){
  putc(' ');puts0(images.named[i].name);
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
   if(entry&&!(entry&3)&&(entry<0x2780||(entry>=0x6000&&entry<0x7800))){last_status=call_app((RiscEntry)entry,p);return;}
  }
 }
 if(launch_named(name,p))return;
 last_status=127;line("NO APP");
}
/* Small ROM filters accept a named file or fd 0's bounded stream.
   The existing run wc ROM app retains its historical byte-count behavior. */
static int stream_source(char *p,const u8 **data,u32 *n){
 char *name=token(&p);
 if(*p)return 2;
 int named=*name&&!(name[0]=='-'&&!name[1]);
 struct file *f=named?file_find(name,0):stdin_file;
 if(!f&&named)return 1;
 *data=f?f->data:0;*n=f?f->len:0;return 0;
}
static int number(const char *p,u32 *n){
 volatile u32 v=0;if(!*p)return 0;
 while(*p){u32 d=(u8)*p++-'0';if(d>9||v>128)return 0;v=(v<<3)+(v<<1)+d;}
 if(v>128)return 0;*n=v;return 1;
}
static __attribute__((noinline)) int filter(char kind,char *p){
 const u8 *data;u32 n,lines=10;char *pat=0;
 if(kind=='h'&&p[0]=='-'&&p[1]=='n'&&(p[2]==' '||!p[2])){
  token(&p);if(!number(token(&p),&lines))return 2;
 }
 if(kind=='g'){pat=token(&p);if(!*pat)return 2;}
 int err=stream_source(p,&data,&n);if(err)return err==1?3:err;
 if(kind=='c'){
  if(stream_write(data,n)<0)return 1;
  /* Preserve the v0.6 display-only cat FILE line ending. Pipes and
     redirects are always byte-exact, including missing final LF/NUL. */
  if(*p&&!(p[0]=='-'&&!p[1])&&!redirect_file&&(!n||data[n-1]!='\n'))putc('\n');
  return 0;
 }
 if(kind=='h'){
  u32 i=0;while(i<n&&lines){if(data[i++]=='\n')lines--;}
  return stream_write(data,i)<0?1:0;
 }
 if(kind=='w'){
  u32 l=0,w=0,in=0;
  for(u32 i=0;i<n;i++){
   u8 c=data[i];if(c=='\n')l++;
   if(c==' '||c=='\n'||c=='\r'||c=='\t')in=0;
   else if(!in){w++;in=1;}
  }
  putu(l);putc(' ');putu(w);putc(' ');putu(n);putc('\n');return 0;
 }
 /* Literal case-sensitive grep. No regular expressions or quoting. */
 u32 match=0;
 for(u32 start=0;start<n;){
  u32 end=start;while(end<n&&data[end]!='\n')end++;
  u32 next=end+(end<n);
  for(u32 j=start;j<end;j++){
   u32 k=0;while(j+k<end&&pat[k]&&(u8)pat[k]==data[j+k])k++;
   if(!pat[k]){
    if(stream_write(data+start,next-start)<0)return 2;
    match=1;break;
   }
  }
  start=next;
 }
 return match?0:1;
}
static void filter_command(char kind,char *p){
 int rc=filter(kind,p);last_status=rc==3?1:(u32)rc;
 if(rc==2||rc==3||(rc==1&&kind!='g'&&!redirect_error)){
  /* Diagnostics are stderr, never piped or redirected as file data. */
  UART='E';UART='R';UART='R';UART='\n';
 }
}
static __attribute__((noinline)) void command(char *p){
 char *cmd=token(&p);if(!*cmd)return;
 u32 previous=last_status;last_status=0;
 switch(*cmd){
 case 'e':
  if(eq(cmd,"echo")){if(script_mode)unquote(p);line(p);return;}
  if(eq(cmd,"exec")){exec_image(p);return;}
  break;
 case 'b':
  if(eq(cmd,"batch")){batch_start(p);return;}
  break;
 case 'h':
  if(eq(cmd,"help")){line("ECHO SUM SET GET WRITE CAT LS RM");line("PROGRAMS RUN LOAD UNLOAD EXEC");line("WRITELN WC HEAD GREP < > >> |");line("BATCH SOURCE TRUE FALSE && ||");return;}
  if(eq(cmd,"head")){filter_command('h',p);return;}
  break;
 case 'l':
  if(eq(cmd,"load")){if(job_mode){last_status=2;line("JOB CMD");}else load_image(p);return;}
  if(eq(cmd,"ls")){listing();return;}
  break;
 case 'u':
  if(eq(cmd,"unload")){unload_image(p);return;}
  break;
 case 'r':
  if(eq(cmd,"run")){launch(p);return;}
  if(eq(cmd,"rm")){if(unlink_file(token(&p))){last_status=1;line("ERR");}return;}
  break;
 case 'p':
  if(eq(cmd,"programs")){programs();return;}
  break;
 case 't':
  if(eq(cmd,"true"))return;
  break;
 case 'f':
  if(eq(cmd,"false")){last_status=1;return;}
  break;
 case 's':
  if(eq(cmd,"source")){source_file(p);return;}
  if(eq(cmd,"status")){last_status=previous;putu(previous);putc('\n');return;}
  if(eq(cmd,"sum")){
   if(script_mode)unquote(p);
   if(p[0]<'0'||p[0]>'9'||p[1]){last_status=2;line("ERR");return;}
   volatile u32 n=p[0]-'0';u32 s=0;while(n){s+=n;n--;}
   putu(s);putc('\n');return;
  }
  if(eq(cmd,"set")){
   char *name=token(&p);if(script_mode)unquote(p);
   if(!validname(name)||!validstr(p,DATALEN)){last_status=2;line("ERR");return;}
   struct entry *v=find(vars,name,1);if(!v){last_status=1;line("ERR");return;}
   copy(v->value,p,DATALEN);return;
  }
  break;
 case 'g':
  if(eq(cmd,"grep")){filter_command('g',p);return;}
  if(eq(cmd,"get")){
   char *name=token(&p);struct entry *v=find(vars,name,0);
   if(!v){last_status=1;line("ERR");}else line(v->value);return;
  }
  break;
 case 'w': {
  if(eq(cmd,"wc")){filter_command('w',p);return;}
  int nl=eq(cmd,"writeln");
  if(nl||eq(cmd,"write")){
   char *name=token(&p);if(script_mode)unquote(p);if(write_text(name,p,nl)){last_status=1;line("ERR");}return;
  }
  break;
 }
 case 'c':
  if(eq(cmd,"cat")){filter_command('c',p);return;}
  break;
 }
 if(launch_named(cmd,p))return;
 UART='E';UART='R';UART='R';UART='\n';last_status=127;
}
/* Only validated command-boundary state may become executable again. */
static int restore_state(void){
 u32 flag=SESSION_FLAG;
 if(!flag){state.magic=SESSION_MAGIC;state.version=SESSION_VERSION;return 1;}
 if(last_status>255)return 0;
 if(flag==3){ /* Legacy wire format: old header and entire 1 KiB image. */
  if(state.magic!=LEGACY_MAGIC||state.version!=1)return 0;
  images.legacy_size=loaded_entry?IMAGE_MAX:0;
 }else if(flag==4){if(state.magic!=SESSION_MAGIC||state.version!=2)return 0;}
 else if(flag!=1||state.magic!=SESSION_MAGIC||state.version!=SESSION_VERSION||!job_valid())return 0;
 if(loaded_entry){
  if(loaded_entry<EXEC_BASE||!valid_image(images.legacy_size,state.text,loaded_entry-EXEC_BASE))return 0;
 }else if(state.text||images.legacy_size)return 0;
 for(struct entry *v=vars;v<vars+SLOTS;v++)
  if(v->name[0]&&(!validname(v->name)||!validstr(v->value,DATALEN)))return 0;
 for(struct file *f=files;f<files+FSLOTS;f++)
  if(f->len>R_FILE_CAPACITY||(f->name[0]&&!validname(f->name)))return 0;
 for(int i=0;i<NAMED_SLOTS;i++){
  struct installed *a=&images.named[i];
  if(a->name[0]){
   if(!appname(a->name)||!valid_image(a->size,a->text,a->entry))return 0;
   for(int j=0;j<i;j++)if(images.named[j].name[0]&&eq(a->name,images.named[j].name))return 0;
  }else if(a->size||a->text||a->entry)return 0;
 }
 state.magic=SESSION_MAGIC;state.version=SESSION_VERSION;
 return 1;
}
struct stage {char *cmd;char in[NAMELEN],out[NAMELEN];u32 append,pad[2];};
/* Stage grammar: CMD ARGS [< FILE] [> FILE or >> FILE], in either
   order. Split all stages and validate syntax before guest execution. */
static int parse_stage(char *p,struct stage *s){
 while(*p==' ')p++;s->cmd=p;s->in[0]=s->out[0]=0;s->append=0;
 while(*p&&*p!='<'&&*p!='>')p++;
 char *end=p;while(end>s->cmd&&end[-1]==' ')end--;
 if(end==s->cmd)return 0;
 while(*p){
  char op=*p++;char *dest=op=='<'?s->in:s->out;
  if(*dest)return 0;
  if(op=='>'&&*p=='>'){s->append=1;p++;}
  while(*p==' ')p++;
  u32 n=0;
  while(*p&&*p!=' '&&*p!='<'&&*p!='>'){
   u8 c=(u8)*p++;if(c==128)continue;
   if(n==NAMELEN-1)return 0;dest[n++]=c&127;
  }
  if(!n)return 0;dest[n]=0;
  while(*p==' ')p++;
  if(*p&&*p!='<'&&*p!='>')return 0;
 }
 *end=0;return 1;
}
static __attribute__((noinline)) void dispatch(char *p,int meta){
 if(job_mode){job_prepare(p,meta);return;}
 if(!meta){command(p);return;}
 struct stage st[MAX_STAGES];u32 count=0;
 char *next=p;
 for(;;){
  char *q=next;while(*q&&*q!='|')q++;
  int more=*q!=0;*q=0;
  if(count==MAX_STAGES||!parse_stage(next,&st[count]))goto syntax;
  if((count&&st[count].in[0])||(more&&st[count].out[0]))goto syntax;
  count++;if(!more)break;next=q+1;
 }
 struct file *first=st[0].in[0]?file_find(st[0].in,0):0;
 if(st[0].in[0]&&!first)goto syntax;
 for(u32 i=0;i<count;i++){
  stdin_file=i?(i&1?&pipes[0]:&pipes[1]):first;stdin_pos=0;
  struct file *f=0;
  if(i+1<count){f=(i&1?&pipes[1]:&pipes[0]);f->len=0;}
  else if(st[i].out[0]){
   f=file_find(st[i].out,1);if(!f){stdin_file=0;goto syntax;}
   if(!st[i].append)f->len=0;
  }
  redirect_error=0;redirect_file=f;
  /* Every stage updates its own status; the last stage wins. */
  command(st[i].cmd);redirect_file=stdin_file=0;
  if(redirect_error){line(i+1<count?"PIPE FULL":"REDIR FULL");last_status=1;return;}
 }
 return;
syntax:
 line("REDIR ERR");last_status=1;
}
/* Plain transcripts retain the cheap v0.8 scanner. Rare script syntax
   switches only the unexecuted suffix to the quote-aware guest lexer. */
static const u8 lexflags[128]={
 ['<']=1,['>']=1,['|']=3,['"']=2,['\'']=2,['$']=2,['&']=2,['\\']=2
};
static __attribute__((noinline)) void transcript(const volatile u8 *src){
 char buf[129],*p=buf;int meta=0;
 const volatile u8 *start=src;
 for(u32 n=0;n<=128;n++){
  u8 c=*src++;
  if(!c||c==';'||c=='\n'){
   *p=0;if(p!=buf)dispatch(buf,meta);
   if(job.active||!c)break;p=buf;meta=0;start=src;
  }else{
   u8 f=lexflags[c];
   if(f){if(f==2||(f==3&&*src=='|')){script_run(start);return;}meta=1;}*p++=(char)c;
  }
 }
}
static SCRIPT int var_char(u8 c){
 return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_';
}
/* Expand one scalar without field splitting or reinterpreting metacharacters. */
static SCRIPT int emit_literal(char *buf,u32 *n,u8 c){
 if(*n>=128)return 0;
 if(c==' '||c=='<'||c=='>'||c=='|'||c=='\t')c|=128;
 if(c&128)protected_args=1;
 buf[(*n)++]=(char)c;return 1;
}
static SCRIPT int expand(const volatile u8 **srcp,char *buf,u32 *n,int active){
 const volatile u8 *src=*srcp;u8 c=*src;
 char name[8];u32 len=0;const char *val=0;
 if(c=='?'){
  src++;char rev[3];u32 k=0;volatile u32 v=last_status;
  /* status range 0..255, no multiplication/division extension. */
  if(active){
   u32 h=0,t=0;while(v>=100){v-=100;h++;}while(v>=10){v-=10;t++;}
   if(h)rev[k++]='0'+h;if(h||t)rev[k++]='0'+t;rev[k++]='0'+v;
   for(u32 i=0;i<k;i++)if(!emit_literal(buf,n,rev[i]))return 0;
  }
 }else{
  int brace=c=='{';if(brace)src++;
  if(!var_char(*src)){if(brace)return 0;return !active||emit_literal(buf,n,'$');}
  while(var_char(*src)){if(len<7)name[len]=*src;len++;src++;}
  if(brace){if(*src!='}')return 0;src++;}
  if(active){
   if(len<=7){name[len]=0;struct entry *v=find(vars,name,0);if(v)val=v->value;}
   if(!val||!*val){if(!emit_literal(buf,n,128))return 0;}
   else while(*val)if(!emit_literal(buf,n,(u8)*val++))return 0;
  }
 }
 *srcp=src;return 1;
}
static const u8 script_special[128]={
 [0]=1,[';']=1,['\n']=1,['&']=1,['|']=1,['<']=1,['>']=1,['"']=1,['\'']=1,['$']=1,['\\']=1,['\t']=1
};
static SCRIPT void script_run(const volatile u8 *src){
 char local[129],*buf=job_mode?job.cmd:local;u32 n=0,opened=0;u8 quote=0;
 int meta=0,active=1,need=0,had=0;
 if(job_mode){need=job.link;active=need==1?last_status==0:need==2?last_status!=0:1;}
 u32 old_mode=script_mode;protected_args=0;
 for(;;){
  u8 c=*src++;
  if(c>127)goto syntax;
  if(!quote&&!script_special[c]){
   if(c!=' ')had=1;
   if(active){if(n==128)goto syntax;buf[n++]=(char)c;}
   continue;
  }
  if(!c&&quote)goto syntax;
  if(!quote){
   int link=0;
   if(c=='&'){if(*src!='&')goto syntax;src++;link=1;}
   else if(c=='|'&&*src=='|'){src++;link=2;}
   if(!c||c==';'||c=='\n'||link){
    if(!had&&(link||need))goto syntax;
    if(had&&active){while(n&&buf[n-1]==' ')n--;buf[n]=0;script_mode=protected_args;dispatch(buf,meta);}
    if(job_mode){job.pos=(u32)(src-job.text)-(!c);if(!c&&job.pos!=job.len)goto syntax;job.link=(u32)link;script_mode=old_mode;return;}
    if(job.active||!c)break;
    active=link==1?last_status==0:link==2?last_status!=0:1;
    need=link;n=0;meta=0;had=0;protected_args=0;continue;
   }
  }
  if(c=='\\'&&quote!='\''){
   c=*src++;if(!c||c>127)goto syntax;
   had=1;if(active&&!emit_literal(buf,&n,c))goto syntax;continue;
  }
  if(c=='"'||c=='\''){
   if(!quote){quote=c;opened=n;had=1;continue;}
   if(c==quote){quote=0;if(active&&n==opened&&!emit_literal(buf,&n,128))goto syntax;continue;}
  }
  if(c=='$'&&quote!='\''){
   had=1;if(!expand(&src,buf,&n,active))goto syntax;continue;
  }
  if(quote){had=1;if(active&&!emit_literal(buf,&n,c))goto syntax;continue;}
  if(c!=' '&&c!='\t')had=1;
  if(active){
   if(n==128)goto syntax;
   if(c=='<'||c=='>'||c=='|')meta=1;
   buf[n++]=(char)(c=='\t'?' ':c);
  }
 }
 script_mode=old_mode;return;
syntax:
 script_mode=old_mode;if(job_mode){job.active=job.count=job.next=0;}last_status=2;line("SCRIPT ERR");
}
static SCRIPT void source_file(char *p){
 char *name=token(&p);
 if(job_mode||source_depth||redirect_file||stdin_file||*p){last_status=2;line("SCRIPT ERR");return;}
 struct file *f=file_find(name,0);
 if(!f){last_status=1;line("ERR");return;}
 u8 buf[129];u32 n=f->len;
 for(u32 i=0;i<n;i++){u8 c=f->data[i];if(!c||c>127){last_status=2;line("SCRIPT ERR");return;}buf[i]=c;}
 buf[n]=0;
 u32 old=script_mode;script_mode=0;source_depth=1;
 transcript(buf);
 source_depth=0;script_mode=old;
}
/* Checkpoint validation uses bounded lengths and no persisted pointers.
   Source bytes are checked when installed, and the lexer rechecks bytes as
   it consumes them (even if a checkpoint is modified externally). */
static SCRIPT int job_valid(void){
 if(!job.len)return !(job.active|job.pos|job.count|job.next|job.link|job.protected|job.pipe.len|job.text[0]);
 if(job.len>JOB_CAP||job.pos>job.len||job.text[job.len]||job.active>1||job.link>2||
    job.count>MAX_STAGES||job.protected>1||job.pipe.len>R_FILE_CAPACITY)return 0;
 if(!job.active)return !job.count&&!job.next;
 if(!job.count)return !job.next;
 if(job.next>=job.count)return 0;
 for(u32 i=job.next;i<job.count;i++){
  struct saved_stage *a=&job.stage[i];
  if(a->off>=sizeof(job.cmd)||!validstr(job.cmd+a->off,sizeof(job.cmd)-a->off)||
     a->append>1||(a->in[0]&&(!validname(a->in)||i))||
     (a->out[0]&&(!validname(a->out)||i+1<job.count)))return 0;
 }
 return 1;
}
static SCRIPT int text_valid(const u8 *p,u32 n){
 /* ASCII, without NUL. Aligned bulk check avoids a byte-at-a-time loop. */
 if(!((u32)p&3)){
  while(n>=4){
   u32 w=*(const aliasword*)p;
   if((w|((w-0x01010101u)&~w))&0x80808080u)return 0;
   p+=4;n-=4;
  }
 }
 while(n--){u8 c=*p++;if(!c||c>127)return 0;}
 return 1;
}
/* batch FILE snapshots an existing guest file. batch (no name) snapshots
   a raw ASCII script from the payload transport; batch - reruns saved text.
   Setup commits separately, so even a large script uses a safe first yield. */
static SCRIPT void batch_start(char *p){
 if(job_mode||job.active||source_depth||redirect_file||stdin_file){last_status=2;line("JOB CMD");return;}
 char *name=token(&p);if(*p)goto bad;
 const u8 *data=0;u32 n=0;
 if(name[0]=='-'&&!name[1]){if(!job.len)goto bad;}
 else {
  if(*name){struct file *f=file_find(name,0);if(!f)goto bad;data=f->data;n=f->len;}
  else{data=(const u8*)(PAYLOAD+1);n=PAYLOAD[0];}
  if(!n||n>JOB_CAP||!text_valid(data,n))goto bad;
  bytes_copy(job.text,data,n);job.text[n]=0;job.len=n;
 }
 job.pos=job.link=job.count=job.next=job.protected=job.pipe.len=0;
 job.active=1;last_status=0;line("JOB READY");return;
bad:
 last_status=2;line("JOB ERR");
}
/* Parse the expanded command on one render, then execute one whole stage on
   each subsequent render. Strings/offsets, never addresses, cross the boundary. */
static SCRIPT void job_prepare(char *p,int meta){
 u32 count=0;char *next=p;
 job.count=job.next=job.pipe.len=0;job.protected=script_mode;
 for(;;){
  struct stage st;
  char *q=next;while(*q&&*q!='|')q++;
  int more=*q!=0;*q=0;
  if(count==MAX_STAGES||!parse_stage(next,&st))goto bad;
  if((count&&st.in[0])||(more&&st.out[0]))goto bad;
  struct saved_stage *a=&job.stage[count];
  a->off=(u32)(st.cmd-job.cmd);copy(a->in,st.in,8);copy(a->out,st.out,8);a->append=st.append;
  count++;if(!more)break;next=q+1;
 }
 job.count=count;return;
bad:
 last_status=1;line("REDIR ERR");
}
static SCRIPT void job_stage(void){
 u32 i=job.next,count=job.count;
 struct saved_stage *a=&job.stage[i];struct file *f=0;
 stdin_pos=0;stdin_file=i?&job.pipe:(a->in[0]?file_find(a->in,0):0);
 if(a->in[0]&&!stdin_file)goto bad;
 if(i+1<count){f=&pipes[0];f->len=0;}
 else if(a->out[0]){
  f=file_find(a->out,1);if(!f)goto bad;
  if(!a->append)f->len=0;
 }
 script_mode=job.protected;redirect_error=0;redirect_file=f;
 command(job.cmd+a->off);redirect_file=stdin_file=0;script_mode=0;
 if(redirect_error){line(i+1<count?"PIPE FULL":"REDIR FULL");last_status=1;goto end;}
 if(i+1<count){
  bytes_copy(job.pipe.data,f->data,f->len);job.pipe.len=f->len;job.next=i+1;return;
 }
 goto end;
bad:
 stdin_file=0;last_status=1;line("REDIR ERR");
end:
 job.count=job.next=job.pipe.len=0;
}
static SCRIPT void resume_job(void){
 job_mode=1;
 if(job.count)job_stage();else script_run(job.text+job.pos);
 job_mode=0;
 if(job.active&&!job.count&&job.pos==job.len&&!job.link)job.active=0;
}
/* Transport control tokens: import/probe is empty and never advances;
   resume advances exactly one guest-owned boundary; cancel abandons the
   remaining work, not already committed earlier effects. */
static SCRIPT int pending_control(void){
 if(!job.active)return 0;
 const char *p=(const char*)INPUT;
 if(!*p)return 1;
 if(eq(p,"resume")){resume_job();return 1;}
 if(eq(p,"cancel")){job.active=job.count=job.next=job.pipe.len=0;last_status=130;line("CANCELLED");return 1;}
 line("JOB BUSY");return 1;
}
void shell(void){
 if(!restore_state()){line("BAD STATE");return;}
 if(!pending_control())transcript(INPUT);
 SESSION_COMMIT=job.active?2:job.len?1:3;
}
