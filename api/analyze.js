import { analyzeRequest, MAX_BODY_BYTES } from '../lib/analysis.js';

export default async function handler(req,res){
  res.setHeader('Cache-Control','no-store');
  if(req.method!=='POST'){
    res.setHeader('Allow','POST');
    return res.status(405).json({error:'POST required.'});
  }
  if(Number(req.headers['content-length'])>MAX_BODY_BYTES)
    return res.status(413).json({error:'Request too large.'});
  try{
    const body=typeof req.body==='string'?JSON.parse(req.body):req.body;
    const result=await analyzeRequest({access:req.headers['x-echo-access'],body});
    return res.status(result.status).json(result.body);
  }catch{
    return res.status(400).json({error:'Invalid JSON request.'});
  }
}
