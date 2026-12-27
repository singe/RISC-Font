N,W=100,30
FIRST=0xE000
prompts=[chr(FIRST+i) for i in range(N)]
STOP=chr(0xE064)
sheet=[c+STOP for c in prompts]
