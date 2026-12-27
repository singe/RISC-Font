; Consumer with a private buffer. Sum unsigned bytes across short reads.
define i32 @tally(ptr %unused, i32 %zero, ptr %read, ptr %report) {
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
  call void %report(i32 %total, i32 %sum)
  ret i32 0
}
