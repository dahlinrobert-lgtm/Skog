import test from "node:test";
import assert from "node:assert/strict";
import { createWatchAreaRepository, fromDatabaseArea } from "../src/watch-area-repository.mjs";

function mockClient(userId = "user-a") {
  const calls = [];
  const row = { id:"area-1",name:"Min skog",geom:{type:"Point",coordinates:[19.6,63.7]},radius_m:5000,enabled:true,created_at:"2026-01-01",updated_at:"2026-01-01" };
  const client = {
    calls,
    auth:{getUser:async()=>({data:{user:userId?{id:userId}:null},error:null})},
    from(table){
      const query={table,operation:null,payload:null,filters:[],select(){return this},order(){return Promise.resolve({data:[row],error:null})},insert(payload){this.operation="insert";this.payload=payload;return this},update(payload){this.operation="update";this.payload=payload;return this},delete(){this.operation="delete";return this},eq(k,v){this.filters.push([k,v]);return this},single(){return Promise.resolve({data:row,error:null})}};
      calls.push(query);return query;
    }
  };
  return client;
}

test("list requires an authenticated user and reads only the customer table", async()=>{
 const client=mockClient();const repo=createWatchAreaRepository(client);
 const areas=await repo.list();
 assert.equal(areas[0].type,"radius");assert.equal(client.calls[0].table,"watch_areas");
});
test("create derives user_id from the authenticated session",async()=>{
 const client=mockClient();const repo=createWatchAreaRepository(client);
 await repo.create({name:"A",type:"radius",center:[19.6,63.7],radiusM:1000});
 assert.equal(client.calls[0].payload.user_id,"user-a");
});
test("update is constrained by row id and derives owner from session",async()=>{
 const client=mockClient();const repo=createWatchAreaRepository(client);
 await repo.update("area-1",{name:"B",type:"radius",center:[19.6,63.7],radiusM:1000});
 assert.deepEqual(client.calls[0].filters,[["id","area-1"]]);
 assert.equal(client.calls[0].payload.user_id,"user-a");
});
test("delete is constrained by row id",async()=>{
 const client=mockClient();const repo=createWatchAreaRepository(client);
 await repo.remove("area-1");
 assert.deepEqual(client.calls[0].filters,[["id","area-1"]]);
});
test("unauthenticated calls are rejected before database access",async()=>{
 const client=mockClient(null);const repo=createWatchAreaRepository(client);
 await assert.rejects(repo.list(),/Authentication required/);
 assert.equal(client.calls.length,0);
});
test("database geometries are mapped back to radius and polygon models",()=>{
 assert.equal(fromDatabaseArea({id:"1",name:"R",geom:{type:"Point",coordinates:[1,2]},radius_m:100,enabled:true}).type,"radius");
 assert.equal(fromDatabaseArea({id:"2",name:"P",geom:{type:"Polygon",coordinates:[]},radius_m:null,enabled:true}).type,"polygon");
});
