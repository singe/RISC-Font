from pathlib import Path
root=Path(__file__).resolve().parents[1]
source='int main(){puts("hello")@return 7@}'
transform='int main(){int c=getchar()@while(c!=-1){if(c!=10){putchar(c-32)@}if(c==10){putchar(c)@}c=getchar()@}return 0@}'
install='csrc h.c '+source+';cc h.c;csrc up.c '+transform+';cc up.c -o up;'
pipeline='./a.out | ./up > msg'
run=['./a.out','status',pipeline,'cat msg','fsck']
body=install+';'.join(run)+';'
head=['$ fsck','OK','$ cat msg','HELLO','$ '+pipeline,'$ status','7','$ ./a.out','hello']
