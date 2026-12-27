; Stream identity, including when used in the middle of a job.
define i32 @pump(ptr %read, ptr %write) {
entry:
  %buf = alloca [96 x i8], align 4
  br label %fetch
fetch:
  %n = call i32 %read(ptr %buf, i32 96)
  %done = icmp eq i32 %n, 0
  br i1 %done, label %ok, label %send
send:
  %actual = call i32 %write(ptr %buf, i32 %n)
  %complete = icmp eq i32 %actual, %n
  br i1 %complete, label %fetch, label %err
ok:
  ret i32 0
err:
  ret i32 1
}
