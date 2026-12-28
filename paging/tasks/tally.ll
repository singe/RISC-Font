; Consumer with a private buffer. Sum unsigned bytes across short reads.
define i32 @tally(ptr %read, ptr %write) {
entry:
  %buf = alloca [32 x i8], align 4
  br label %fetch
fetch:
  %total = phi i32 [0,%entry],[%more,%step]
  %sum = phi i32 [0,%entry],[%s,%step]
  %n = call i32 %read(ptr %buf, i32 32)
  %end = icmp eq i32 %n, 0
  %more = add i32 %total, %n
  br i1 %end, label %finish, label %step
step:
  %i = phi i32 [0,%fetch],[%next,%step]
  %acc = phi i32 [%sum,%fetch],[%s,%step]
  %p = getelementptr i8, ptr %buf, i32 %i
  %byte = load i8, ptr %p
  %v = zext i8 %byte to i32
  %s = add i32 %acc, %v
  %next = add i32 %i, 1
  %last = icmp eq i32 %next, %n
  br i1 %last, label %fetch, label %step
finish:
  ; Reuse the input buffer. Place values for two bounded unsigned integers.
  br label %number
number:
  %value = phi i32 [%total,%finish],[%sum,%separator]
  %start = phi i32 [0,%finish],[%past,%separator]
  br label %digit
digit:
  %rest = phi i32 [%value,%number],[%r,%advance]
  %pos = phi i32 [%start,%number],[%nextpos,%advance]
  %place = phi i32 [100000,%number],[%nextplace,%advance]
  br label %subtract
subtract:
  %r = phi i32 [%rest,%digit],[%rem,%again]
  %ascii = phi i8 [48,%digit],[%inc,%again]
  %small = icmp ult i32 %r, %place
  br i1 %small, label %emit, label %again
again:
  %rem = sub i32 %r, %place
  %inc = add i8 %ascii, 1
  br label %subtract
emit:
  %dest = getelementptr i8, ptr %buf, i32 %pos
  store i8 %ascii, ptr %dest
  %first = icmp eq i32 %pos, %start
  %zero = icmp eq i8 %ascii, 48
  %skip = and i1 %first, %zero
  %endpos = add i32 %pos, 1
  %lastdigit = icmp eq i32 %place, 1
  br i1 %lastdigit, label %endnum, label %advance
advance:
  %nextpos = select i1 %skip, i32 %pos, i32 %endpos
  %p1 = icmp eq i32 %place, 100000
  %p2 = icmp eq i32 %place, 10000
  %p3 = icmp eq i32 %place, 1000
  %p4 = icmp eq i32 %place, 100
  %v4 = select i1 %p4, i32 10, i32 1
  %v3 = select i1 %p3, i32 100, i32 %v4
  %v2 = select i1 %p2, i32 1000, i32 %v3
  %nextplace = select i1 %p1, i32 10000, i32 %v2
  br label %digit
endnum:
  %out = getelementptr i8, ptr %buf, i32 %endpos
  %past = add i32 %endpos, 1
  %count = icmp eq i32 %start, 0
  br i1 %count, label %separator, label %flush
separator:
  store i8 32, ptr %out
  br label %number
flush:
  store i8 10, ptr %out
  %sent = call i32 %write(ptr %buf, i32 %past)
  ret i32 0
}
