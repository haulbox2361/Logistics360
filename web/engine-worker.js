/* Runs the Smart Analyzer engine off the main thread so the page stays responsive. */
importScripts('engine.js');
onmessage=e=>{const{id,type,payload}=e.data;if(type==='ping'){postMessage({id,res:'pong'});return}
 try{const prog=m=>postMessage({id,progress:m});const res=type==='load'?Engine.load(payload.buf,payload.opt,prog):type==='columns'?Engine.columns():Engine[type](payload,prog);postMessage({id,res})}catch(err){postMessage({id,error:err.message||String(err)})}};
