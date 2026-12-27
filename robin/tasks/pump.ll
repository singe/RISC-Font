; Producer repeatedly offers up to 96 bytes. write can block mid-offer.
define i32 @pump(ptr %source, i32 %size, ptr %write, ptr %unused) {
entry:
  br label %loop
loop:
  %pos = phi i32 [0,%entry], [%next,%sent]
  %done = icmp eq i32 %pos, %size
  br i1 %done, label %ok, label %send
send:
  %p = getelementptr i8, ptr %source, i32 %pos
  %left = sub i32 %size, %pos
  %short = icmp ult i32 %left, 96
  %n = select i1 %short, i32 %left, i32 96
  %actual = call i32 %write(ptr %p, i32 %n)
  %complete = icmp eq i32 %actual, %n
  br i1 %complete, label %sent, label %err
sent:
  %next = add i32 %pos, %actual
  br label %loop
ok:
  ret i32 0
err:
  ret i32 1
}
