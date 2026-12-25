// In-memory fixture only; no fetch, credentials, or remote SDK.
const owner={id:'fixture-owner',email:'fixture@example.invalid'};
const other={id:'fixture-other',email:'fixture-other@example.invalid'};
const database=()=>({rows:new Map(),sequence:0});
export function createClient(){return clientFor(owner,database());}
export function createTwoAccountClients(){
  const state=database();
  return [clientFor(owner,state),clientFor(other,state)];
}
function clientFor(user,state){
  let session=null,listener=()=>{};
  const {rows}=state;
  const ok=data=>({data,error:null});
  const requireSession=()=>{if(!session)throw new Error('fixture authentication required');};
  const auth={
    async getSession(){return ok({session});},
    async getUser(){return ok({user:session?.user??null});},
    onAuthStateChange(fn){listener=fn;return {data:{subscription:{unsubscribe(){}}}};},
    async signInWithPassword({email,password}){
      if(email!==user.email||password!=='fixture-only-not-a-password')throw new Error('unexpected fixture login');
      session={user};listener('SIGNED_IN',session);return ok({session});
    },
    async signOut(){session=null;listener('SIGNED_OUT',null);return ok({});},
  };
  return {auth,from(table){
    requireSession();
    if(table!=='watch_areas')throw new Error('unexpected fixture table');
    const check=payload=>{if(payload.user_id!==user.id)throw new Error('unexpected fixture owner');};
    const row=(id,payload)=>({...payload,id,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'});
    const visible=value=>value?.user_id===user.id;
    function filters(){
      const values=new Map();
      return {eq(column,value){if(!['id','user_id'].includes(column))throw new Error('unexpected fixture filter');values.set(column,value);return this;},
        matches(value){return visible(value)&&[...values].every(([key,wanted])=>value[key]===wanted);}};
    }
    return {
      select(){const f=filters();return {eq(column,value){f.eq(column,value);return this;},order:async()=>{requireSession();return ok([...rows.values()].filter(v=>f.matches(v)));}};},
      insert(payload){check(payload);const id='fixture-'+(++state.sequence),value=row(id,payload);rows.set(id,value);return {select:()=>({single:async()=>ok(value)})};},
      update(payload){
        if(Object.hasOwn(payload,'user_id'))check(payload);
        else if(Object.keys(payload).length!==1||typeof payload.enabled!=='boolean')throw new Error('unexpected fixture status patch');
        const f=filters();
        return {eq(column,value){f.eq(column,value);return this;},select(){return {single:async()=>{
          requireSession();
          const matches=[...rows.values()].filter(v=>f.matches(v));
          if(matches.length!==1)throw new Error('unknown fixture row');
          const old=matches[0],value=row(old.id,{...old,...payload});rows.set(old.id,value);return ok(value);
        }};}};
      },
      delete(){return {eq:async(column,id)=>{requireSession();if(column!=='id'||!visible(rows.get(id)))throw new Error('unknown fixture row');rows.delete(id);return ok(null);}};},
    };
  }};
}
