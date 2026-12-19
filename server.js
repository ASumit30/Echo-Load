import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { analyzeRequest, MAX_BODY_BYTES } from './lib/analysis.js';

const index = new URL('./public/index.html',import.meta.url);
function json(res,status,body){
  res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});
  res.end(JSON.stringify(body));
}
const server=createServer(async(req,res)=>{
  const path=new URL(req.url,'http://localhost').pathname;
  if(req.method==='GET'&&(path==='/'||path==='/index.html')){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});return res.end(await readFile(index));
  }
  if(path!=='/api/analyze')return json(res,404,{error:'Not found.'});
  if(req.method!=='POST')return json(res,405,{error:'POST required.'});
  if(Number(req.headers['content-length'])>MAX_BODY_BYTES)return json(res,413,{error:'Request too large.'});
  try{
    const chunks=[];let length=0;
    for await(const chunk of req){
      length+=chunk.length;
      if(length>MAX_BODY_BYTES){json(res,413,{error:'Request too large.'});return;}
      chunks.push(chunk);
    }
    const body=JSON.parse(Buffer.concat(chunks).toString('utf8'));
    const result=await analyzeRequest({access:req.headers['x-echo-access'],body});
    return json(res,result.status,result.body);
  }catch{if(!res.headersSent)json(res,400,{error:'Invalid JSON request.'});}
});
const port=Number(process.env.PORT)||3000;
server.listen(port,'127.0.0.1',()=>console.log('Echo-Load: http://localhost:'+port));
