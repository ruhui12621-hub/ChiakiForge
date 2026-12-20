"""Read-only MCP stdio server for ChiakiForge. Requires only Python 3.9+."""
import base64
import json
import sys
import video

PROTOCOLS = ('2025-06-18','2025-03-26','2024-11-05','2025-11-25')
TOOLS = [
    {'name':'ps5_frame','description':'Read a new PNG from the local UGREEN capture card via OBS. No game input. Default half size. Use step=1 for small text. Crop coordinates are in original source pixels.',
     'inputSchema':{'type':'object','properties':{
        'step':{'type':'integer','enum':[1,2,4],'default':2},
        'crop':{'type':'array','items':{'type':'integer','minimum':0},'minItems':4,'maxItems':4,
                'description':'[left, top, width, height] before resizing'}},'additionalProperties':False},
     'annotations':{'readOnlyHint':True,'openWorldHint':False}},
    {'name':'ps5_video_status','description':'Request a fresh OBS render and return resolution, render ID and age in ms without an image.',
     'inputSchema':{'type':'object','properties':{},'additionalProperties':False},
     'annotations':{'readOnlyHint':True,'openWorldHint':False}}
]

def text(obj):
    return {'type':'text','text':json.dumps(obj,ensure_ascii=True)}

def dispatch(req):
    rid=req.get('id')
    def fail(code,msg):return {'jsonrpc':'2.0','id':rid,'error':{'code':code,'message':msg}}
    if req.get('jsonrpc')!='2.0' or not isinstance(req.get('method'),str):
        return fail(-32600,'Invalid request')
    if 'id' not in req:return None
    method=req['method']
    params=req.get('params',{})
    if not isinstance(params,dict):return fail(-32602,'Invalid params')
    if method=='initialize':
        v=params.get('protocolVersion')
        result={'protocolVersion':v if v in PROTOCOLS else PROTOCOLS[0],
                'capabilities':{'tools':{'listChanged':False}},
                'serverInfo':{'name':'chiakiforge-video','version':'1.0.0'}}
    elif method=='ping': result={}
    elif method=='tools/list':result={'tools':TOOLS}
    elif method=='tools/call':
        name=params.get('name')
        args=params.get('arguments',{})
        if not isinstance(args,dict):return fail(-32602,'Invalid arguments')
        try:
            if name=='ps5_video_status' and not args:
                result={'content':[text(video.capture(pixels=False)[0])]}
            elif name=='ps5_frame':
                if set(args)-{'step','crop'}:return fail(-32602,'Unexpected argument')
                step=args.get('step',2)
                crop=args.get('crop')
                if type(step)!=int or step not in (1,2,4):return fail(-32602,'Invalid step')
                if crop is not None and (not isinstance(crop,list) or len(crop)!=4 or any(type(i)!=int for i in crop)):
                    return fail(-32602,'Invalid crop')
                meta,buf=video.snapshot(step=step,crop=crop)
                result={'content':[text(meta),{'type':'image','mimeType':'image/png','data':base64.b64encode(buf).decode('ascii')}]}
            else:return fail(-32602,'Unknown tool or invalid arguments')
        except Exception as exc:
            result={'isError':True,'content':[text({'ok':False,'error':str(exc)})]}
    else:return fail(-32601,'Method not found')
    return {'jsonrpc':'2.0','id':rid,'result':result}

if __name__=='__main__':
    for line in sys.stdin.buffer:
        try:
            obj=json.loads(line)
            response=dispatch(obj if isinstance(obj,dict) else {})
        except (ValueError,UnicodeError):
            response={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if response is not None:
            print(json.dumps(response,separators=(',',':')),flush=True)
