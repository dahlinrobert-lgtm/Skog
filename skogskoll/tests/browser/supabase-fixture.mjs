// In-memory fixture only; no fetch, credentials, or remote SDK.
export function createClient() {
  const user = { id: 'fixture-owner', email: 'fixture@example.invalid' };
  let session = null, listener = () => {}, sequence = 0;
  const rows = new Map();
  const ok = data => ({data, error: null});
  const requireSession = () => { if (!session) throw new Error('fixture authentication required'); };
  const auth = {
    async getSession() { return ok({session}); },
    async getUser() { return ok({user: session?.user ?? null}); },
    onAuthStateChange(fn) { listener = fn; return {data:{subscription:{unsubscribe(){}}}}; },
    async signInWithPassword({email,password}) {
      if (email !== user.email || password !== 'fixture-only-not-a-password') throw new Error('unexpected fixture login');
      session = {user}; listener('SIGNED_IN',session); return ok({session});
    },
    async signOut() { session = null; listener('SIGNED_OUT',null); return ok({}); },
  };
  return {auth, from(table) {
    requireSession();
    if(table !== 'watch_areas') throw new Error('unexpected fixture table');
    function check(payload) { if(payload.user_id !== user.id) throw new Error('unexpected fixture owner'); }
    function row(id,payload) { return {...payload,id,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}; }
    return {
      select() { return {order:async()=>ok([...rows.values()])}; },
      insert(payload) { check(payload); const id='fixture-'+(++sequence); const value=row(id,payload); rows.set(id,value); return {select:()=>({single:async()=>ok(value)})}; },
      update(payload) { check(payload); return {eq(column,id) { if(column!=='id'||!rows.has(id)) throw new Error('unknown fixture row'); const value=row(id,{...rows.get(id),...payload}); rows.set(id,value); return {select:()=>({single:async()=>ok(value)})}; }}; },
      delete() { return {eq:async(column,id)=>{ if(column!=='id'||!rows.delete(id)) throw new Error('unknown fixture row'); return ok(null); }}; },
    };
  }};
}
