export async function api(path,options){
 const response=await fetch(path,options);
 const data=await response.json().catch(()=>({}));
 if(!response.ok){const detail=data.detail;throw new Error(typeof detail==='string'?detail:Array.isArray(detail)?detail.map(e=>`${(e.loc||[]).join('.')}: ${e.msg}`).join('; '):`HTTP ${response.status}`)}
 return data;
}
export const search=(q,demo)=>api(`/api/medicines?q=${encodeURIComponent(q)}&demo=${demo}`);
export const compare=(id,units)=>api(`/api/alternatives/${id}?units=${units}`);
