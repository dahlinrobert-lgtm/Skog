import test from 'node:test';
import assert from 'node:assert/strict';
import { createClient } from './browser/supabase-fixture.mjs';
import { createWatchAreaRepository } from '../src/watch-area-repository.mjs';

const credentials={email:'fixture@example.invalid',password:'fixture-only-not-a-password'};
const area={name:'Synthetic fixture',type:'radius',center:[19.67,63.75],radiusM:5000};

test('isolated synthetic auth and actual repository CRUD use in-memory fixture',async()=>{
  const client=createClient(), repo=createWatchAreaRepository(client);
  const events=[];
  client.auth.onAuthStateChange((event,session)=>events.push([event,Boolean(session)]));
  await assert.rejects(repo.list(), /Authentication required/);
  await client.auth.signInWithPassword(credentials);
  assert.deepEqual(await repo.list(),[]);
  const saved=await repo.create(area);
  assert.equal(saved.name,area.name);
  assert.deepEqual(saved.center,area.center);
  await repo.update(saved.id,{...area,name:'changed fixture'});
  assert.equal((await repo.list())[0].name,'changed fixture');
  await repo.remove(saved.id);
  assert.deepEqual(await repo.list(),[]);
  await client.auth.signOut();
  await assert.rejects(repo.list(),/Authentication required/);
  assert.deepEqual(events,[['SIGNED_IN',true],['SIGNED_OUT',false]]);
});

test('fixture rejects unexpected identities, tables and row ids; state is per client',async()=>{
  const a=createClient(),b=createClient();
  await assert.rejects(a.auth.signInWithPassword({...credentials,email:'another@example.invalid'}),/unexpected fixture login/);
  await a.auth.signInWithPassword(credentials);
  await b.auth.signInWithPassword(credentials);
  const r=createWatchAreaRepository(a);
  await r.create(area);
  assert.deepEqual(await createWatchAreaRepository(b).list(),[]);
  assert.throws(()=>a.from('other'),/unexpected fixture table/);
  assert.throws(()=>a.from('watch_areas').insert({user_id:'not-owner'}),/unexpected fixture owner/);
  await assert.rejects(r.remove('no-such-id'),/unknown fixture row/);
});
