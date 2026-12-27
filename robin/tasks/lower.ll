; Read up to 64 bytes and write them to the assigned pipe or stdout.
define i32 @lower(ptr %unused, i32 %zero, ptr %read, ptr %write) {
entry:
  %buf = alloca [64 x i8], align 4
  br label %fetch
fetch:
  %n = call i32 %read(ptr %buf, i32 64)
  %eof = icmp eq i32 %n, 0
  br i1 %eof, label %done, label %step
step:
  %i = phi i32 [0,%fetch],[%next,%advance]
  %p = getelementptr i8, ptr %buf, i32 %i
  %v = load i8, ptr %p
  %wide = zext i8 %v to i32
  %index = sub i32 %wide, 65
  %upper = icmp ult i32 %index, 26
  br i1 %upper, label %map, label %advance
map:
  %lc = add i8 %v, 32
  store i8 %lc, ptr %p
  br label %advance
advance:
  %next = add i32 %i, 1
  %last = icmp eq i32 %next, %n
  br i1 %last, label %flush, label %step
flush:
  %actual = call i32 %write(ptr %buf, i32 %n)
  br label %fetch
done:
  ret i32 0
}
